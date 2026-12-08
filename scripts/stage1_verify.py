"""Stage 1: verify each downloaded source against its own stated figures.

Reads data/raw/ only (plus AmazonQAC train parquet FOOTERS over HTTP; no train rows are downloaded).
Writes results/stage1_counts.json and prints a table. Counts only: no query or product text is written.
"""
import gzip
import json
import pickle
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "data" / "raw"
rows = []  # (source, item, observed, stated, stated_where, status)


def check(source, item, observed, stated=None, where="", tol=0):
    if observed is None:
        status = "NOT VERIFIED"
    elif stated is None:
        status = "observed (no stated figure)"
    elif isinstance(stated, (int, float)) and isinstance(observed, (int, float)):
        status = "MATCH" if abs(observed - stated) <= tol else "DIFFERS"
    else:
        status = "MATCH" if observed == stated else "DIFFERS"
    rows.append({"source": source, "item": item, "observed": observed, "stated": stated,
                 "stated_where": where, "status": status})


def read_qrels(p):
    q = defaultdict(dict)
    for line in open(p):
        t, _, d, g = line.split()
        q[t][d] = int(g)
    return q


def read_queries(p):
    out = {}
    with open(p, encoding="utf-8", newline="") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if not line or line == "id\tquery":
                continue
            qid, text = line.split("\t", 1)
            out[qid] = text
    return out


# ---------------------------------------------------------------- TREC Product Search
P23 = "TREC 2023 overview, arXiv:2311.07861v2, Table 1 / section 2"
ids = set()
with gzip.open(R / "trec/corpus-simple.jsonl.gz", "rt") as f:
    n_docs = 0
    empty_title = 0
    for line in f:
        d = json.loads(line)
        ids.add(str(d["docid"]))
        n_docs += 1
        empty_title += not d["title"].strip()
check("TREC", "corpus products (corpus-simple.jsonl.gz)", n_docs, 1_661_907, P23 + " (1,661,907 is the top of the all-locale id space; the released corpus is US-only, per the build notebook)")
check("TREC", "corpus products, brief's figure", n_docs, 1_800_000, "project brief ('1.8M'; ESCI all-locale products are 1,802,772)", tol=50_000)
full_ids = set()
with gzip.open(R / "trec/corpus.jsonl.gz", "rt") as f:
    for line in f:
        full_ids.add(str(json.loads(line)["docid"]))
check("TREC", "corpus.jsonl.gz products (same docids as simple)", len(full_ids), n_docs, "consistency")
check("TREC", "corpus.jsonl.gz docids == corpus-simple docids", full_ids == ids, True, "consistency")
check("TREC", "unique docids", len(ids))
check("TREC", "products with empty title", empty_title)
m = pickle.load(open(R / "trec/trecid2asin.pickle", "rb"))
check("TREC", "trecid2asin entries", len(m))

q23 = read_queries(R / "trec/2023-test-queries.tsv")
q24 = read_queries(R / "trec/2024-test-queries.tsv")
qr23 = read_qrels(R / "trec/2023-product-qrels.txt")
qr24 = read_qrels(R / "trec/2024-qrels.txt")
check("TREC", "2023 test queries", len(q23), 926, P23)
check("TREC", "2023 judged topics in qrels file", len(qr23), 182, P23 + " ('182 evaluated'; text also says 186)")
check("TREC", "2023 judged topics, paper's other figure", len(qr23), 186, P23 + " ('judged test set of 186 queries')")
check("TREC", "2023 judgments", sum(len(v) for v in qr23.values()))
check("TREC", "2023 judged topics absent from the query file", len(set(qr23) - set(q23)), 0, "consistency")
check("TREC", "2023 topics with no grade>=2 product", sum(1 for v in qr23.values() if max(v.values()) < 2))
check("TREC", "2023 queries that are a bare ASIN (B0 + 8 chars)",
      sum(1 for t in q23.values() if len(t) == 10 and t.startswith("B0") and t.isalnum()))
check("TREC", "2023 judged queries that are a bare ASIN",
      sum(1 for k in qr23 if len(q23[k]) == 10 and q23[k].startswith("B0") and q23[k].isalnum()), 0, "")
check("TREC", "2023 judged docids not in corpus", len({d for v in qr23.values() for d in v} - ids), 0, "consistency")
check("TREC", "2023 runs pooled", None, 62, P23 + " (Table 2; text says 39 or 49 of them were baselines); not checkable from released files")
for y, qr in (("2023", qr23), ("2024", qr24)):
    outside = Counter(g for v in qr.values() for d, g in v.items() if d not in ids)
    check("TREC", f"{y} judgments on products outside the corpus, by grade", dict(sorted(outside.items())))
    check("TREC", f"{y} judgments of grade >= 1 outside the corpus", sum(n for g, n in outside.items() if g >= 1), 0, "consistency")
check("TREC", "2024 test queries", len(q24))
check("TREC", "2024 judged topics", len(qr24))
check("TREC", "2024 judgments", sum(len(v) for v in qr24.values()))
check("TREC", "2024 judgments with grade -1", sum(1 for v in qr24.values() for g in v.values() if g == -1))
check("TREC", "2024 judged topics absent from the query file", len(set(qr24) - set(q24)), 0, "consistency")
check("TREC", "2024 judged docids not in corpus", len({d for v in qr24.values() for d in v} - ids), 0, "consistency")
g23 = Counter(g for v in qr23.values() for g in v.values())
g24 = Counter(g for v in qr24.values() for g in v.values())
check("TREC", "2023 grade histogram", dict(sorted(g23.items())))
check("TREC", "2024 grade histogram", dict(sorted(g24.items())))
check("TREC", "judged per topic 2023 (median)", statistics.median(len(v) for v in qr23.values()))
check("TREC", "judged per topic 2024 (median)", statistics.median(len(v) for v in qr24.values()))

# ---------------------------------------------------------------- ESCI
PE = "ESCI paper, arXiv:2206.06588v1, Table 1"
ex = pd.read_parquet(R / "esci/shopping_queries_dataset_examples.parquet")
pr = pd.read_parquet(R / "esci/shopping_queries_dataset_products.parquet", columns=["product_id", "product_locale"])
check("ESCI", "example rows, all locales", len(ex), 2_621_738, PE + " (large version, overall)")
check("ESCI", "unique queries, all locales", ex["query_id"].nunique(), 130_652, PE)
us = ex[ex["product_locale"] == "us"]
check("ESCI", "US example rows (judgments)", len(us), 1_819_105, PE)
check("ESCI", "US unique queries", us["query_id"].nunique(), 97_345, PE)
per_q = us.groupby("query_id").size()
check("ESCI", "US judgments per query, mean", round(float(per_q.mean()), 1), 18.7, PE)
check("ESCI", "US judgments per query, median", float(per_q.median()), 16, "project brief ('median 16')")
small = us[us["small_version"] == 1]
check("ESCI", "US small-version rows", len(small), 601_462, PE)
check("ESCI", "US small-version queries", small["query_id"].nunique(), 29_844, PE)
check("ESCI", "US judged distinct products (large version)", us["product_id"].nunique())
check("ESCI", "US judged distinct products, small version", small["product_id"].nunique(), 482_105, "project brief ('482,105-product catalogue')")
check("ESCI", "US small-version judgments per query, median", float(small.groupby("query_id").size().median()))
check("ESCI", "products judged, all locales (large)", ex["product_id"].nunique())
check("ESCI", "US products in products file", int((pr["product_locale"] == "us").sum()))
check("ESCI", "products file rows, all locales", len(pr))
check("ESCI", "US label histogram", dict(Counter(us["esci_label"])))
check("ESCI", "US split histogram (large)", dict(Counter(us["split"])))

# ---------------------------------------------------------------- WANDS
PW = "WANDS README, 'Key features'"
wp = pd.read_csv(R / "wands/product.csv", sep="\t")
wq = pd.read_csv(R / "wands/query.csv", sep="\t")
wl = pd.read_csv(R / "wands/label.csv", sep="\t")
check("WANDS", "products", len(wp), 42_994, PW)
check("WANDS", "queries", len(wq), 480, PW)
check("WANDS", "judgments", len(wl), 233_448, PW)
check("WANDS", "label histogram", dict(Counter(wl["label"])))
check("WANDS", "judgments per query, median", float(wl.groupby("query_id").size().median()))
check("WANDS", "products never judged", int((~wp["product_id"].isin(wl["product_id"])).sum()))

# ---------------------------------------------------------------- AmazonQAC
PQ = "AmazonQAC dataset card (HF)"
t = pq.read_table(R / "amazonqac/test.parquet")
check("AmazonQAC", "test rows", t.num_rows, 20_000, PQ + " ('20k samples')")
check("AmazonQAC", "test unique search terms", len(set(t.column("final_search_term").to_pylist())), 16_700, PQ + " ('16.7K')", tol=50)
check("AmazonQAC", "test columns", t.schema.names)
if "--no-network" not in sys.argv:
    import urllib.request
    import fsspec
    api = json.load(urllib.request.urlopen("https://huggingface.co/api/datasets/amazon/AmazonQAC/tree/main/train"))
    fs = fsspec.filesystem("https")
    n = 0
    for f in api:
        with fs.open("https://huggingface.co/datasets/amazon/AmazonQAC/resolve/main/" + f["path"], block_size=2**20) as fh:
            n += pq.ParquetFile(fh).metadata.num_rows
    check("AmazonQAC", "train rows (parquet footers, 20 parts)", n, 395_000_000, PQ + " ('395 million samples')", tol=1_000_000)
    check("AmazonQAC", "train rows vs brief", n, 395_600_000, "project brief ('395.6M')", tol=100_000)
check("AmazonQAC", "train unique search terms", None, 40_000_000, PQ + " ('40M'); not verified: needs the full 59 GB train set")

# ---------------------------------------------------------------- Home Depot
check("Home Depot", "unique search terms", None, 24_601, "project brief; NOT DOWNLOADED (Kaggle login needed, see docs/legal.md)")

out = {"written_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "checks": rows}
(ROOT / "results/stage1_counts.json").write_text(json.dumps(out, indent=1, default=str))
for r in rows:
    print(f"{r['status']:<28} {r['source']:<10} {r['item']:<52} obs={r['observed']}  stated={r['stated']}")
