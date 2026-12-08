"""Stage 2 data step: stream a 10% row-group sample of AmazonQAC train, two columns only.

Rule (criteria/stage2_criteria.md section 2): 46 of 460 row groups, uniform without replacement,
numpy default_rng(20261208); columns final_search_term and popularity; HTTP range reads only.
Writes data/derived/amazonqac_train_sample_terms.parquet: one row per distinct raw term with
n_rows (searches in the sample), pop_max, pop_min. Gitignored; never committed.
"""
import json
import time
import urllib.request
from pathlib import Path

import fsspec
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/derived/amazonqac_train_sample_terms.parquet"
BASE = "https://huggingface.co/datasets/amazon/AmazonQAC/resolve/main/"

api = sorted(f["path"] for f in json.load(urllib.request.urlopen(
    "https://huggingface.co/api/datasets/amazon/AmazonQAC/tree/main/train")))
fs = fsspec.filesystem("https")
groups = []  # (file, row group index, rows)
for p in api:
    with fs.open(BASE + p, block_size=2**20) as fh:
        md = pq.ParquetFile(fh).metadata
    groups += [(p, i, md.row_group(i).num_rows) for i in range(md.num_row_groups)]
assert len(groups) == 460, len(groups)
pick = sorted(np.random.default_rng(20261208).choice(len(groups), size=46, replace=False).tolist())
print("row groups picked:", pick)

parts, n_rows = [], 0
t0 = time.time()
for k, gi in enumerate(pick):
    p, i, _ = groups[gi]
    with fs.open(BASE + p, block_size=8 * 2**20, cache_type="none") as fh:
        t = pq.ParquetFile(fh).read_row_group(i, columns=["final_search_term", "popularity"])
    n_rows += t.num_rows
    g = t.group_by("final_search_term").aggregate(
        [("popularity", "count"), ("popularity", "max"), ("popularity", "min")])
    parts.append(g)
    print(f"{k + 1}/46 group {gi} ({p.split('/')[-1][:10]}#{i}) rows {t.num_rows} distinct {g.num_rows} "
          f"elapsed {time.time() - t0:.0f}s", flush=True)

allg = pa.concat_tables(parts)
agg = allg.group_by("final_search_term").aggregate(
    [("popularity_count", "sum"), ("popularity_max", "max"), ("popularity_min", "min")])
agg = agg.rename_columns(["final_search_term", "n_rows", "pop_max", "pop_min"])
OUT.parent.mkdir(parents=True, exist_ok=True)
pq.write_table(agg, OUT)
meta = {"row_groups_picked": pick, "rows": n_rows, "distinct_terms": agg.num_rows,
        "terms_with_varying_popularity": int(pc.sum(pc.not_equal(agg["pop_max"], agg["pop_min"])).as_py()),
        "seed": 20261208}
(OUT.parent / "amazonqac_train_sample_meta.json").write_text(json.dumps(meta, indent=1))
print(json.dumps({k: v for k, v in meta.items() if k != "row_groups_picked"}))
