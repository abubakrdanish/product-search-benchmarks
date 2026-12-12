"""Stage 3 Hole@10, aggregates only, under both denominators (Stage 12 write-up support; no new measurement).

results/stage3_holes.json (kept local: it carries per-query values) divided each query's unjudged count by the number
of results returned. The owner's convention (2026-12-11) divides by 10 everywhere. This script recomputes both from
the Stage 3 run files with the Stage 3 bootstrap (10,000 resamples, seed 20261208), asserts that the original
convention reproduces stage3_holes.json exactly, and writes results/stage3_holes_summary.json with aggregates and CIs.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from psb import data  # noqa: E402

SEED, BOOT = 20261208, 10_000
RUNS = ROOT / "runs/stage3"


def read_run(p):
    hits = {}
    for line in open(p):
        q, _, d, r, _, _ = line.split()
        hits.setdefault(q, []).append((int(r), d))
    return {q: [d for _, d in sorted(v)] for q, v in hits.items()}


def mean_ci(x):
    x = np.asarray(x, float)
    b = x[np.random.default_rng(SEED).integers(0, len(x), size=(BOOT, len(x)))].mean(1)
    return float(x.mean()), [float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))]


COLL = {
    "wands": lambda: data.wands(with_docs=False),
    "esci": lambda: data.esci_small(with_docs=False),
    "trec23": lambda: data.trec(2023, with_docs=False),
    "trec24": lambda: data.trec(2024, with_docs=False),
}
orig = json.loads((ROOT / "results/stage3_holes.json").read_text())["collections"]
out = {}
for name, load in COLL.items():
    _, queries, qrels = load()
    qids = sorted(queries, key=int)
    rec = {"n_queries": len(qids)}
    per = {"div10": {}, "div_returned": {}}
    for system in ("bm25", "dense"):
        run = read_run(RUNS / f"{name}-{system}.run")
        unj = np.array([sum(1 for d in run.get(q, [])[:10] if d not in qrels.get(q, {})) for q in qids], float)
        ret = np.array([len(run.get(q, [])[:10]) for q in qids], float)
        per["div10"][system] = unj / 10
        per["div_returned"][system] = np.where(ret > 0, unj / np.maximum(ret, 1), 1.0)
        m10, ci10 = mean_ci(per["div10"][system])
        mr, cir = mean_ci(per["div_returned"][system])
        assert abs(mr - orig[name][system]["hole@10"]) < 1e-12 and np.allclose(cir, orig[name][system]["ci"]), (name, system)
        rec[system] = {"hole@10_div10": m10, "ci_div10": ci10,
                       "hole@10_div_returned": mr, "ci_div_returned": cir,
                       "queries_with_fewer_than_10_results": int((ret < 10).sum()),
                       "queries_with_no_results": int((ret == 0).sum()),
                       "queries_by_unjudged_count_0_to_10": np.bincount(unj.astype(int), minlength=11).tolist()}
    for conv in ("div10", "div_returned"):
        m, ci = mean_ci(per[conv]["dense"] - per[conv]["bm25"])
        rec[f"dense_minus_bm25_{conv}"] = {"diff": m, "ci": ci}
    assert abs(rec["dense_minus_bm25_div_returned"]["diff"] - orig[name]["dense_minus_bm25"]["diff"]) < 1e-12
    out[name] = rec
    print(name, {s: round(rec[s]["hole@10_div10"], 4) for s in ("bm25", "dense")},
          rec["dense_minus_bm25_div10"], flush=True)

(ROOT / "results/stage3_holes_summary.json").write_text(json.dumps({
    "written_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "criteria": "criteria/stage3_criteria.md",
    "systems": {"bm25": "L1, Pyserini BM25 k1 0.9 b 0.4, title + description",
                "dense": "D1, all-MiniLM-L12-v2 (a50ef00143), exact cosine"},
    "convention": "hole@10_div10 = unjudged in the top 10 / 10 (owner's convention, 2026-12-11; used in the README). "
                  "hole@10_div_returned = unjudged / results returned, a query with none counted as 1.0 (the original "
                  "Stage 3 computation, quoted in PREREGISTRATION.md section 1).",
    "bootstrap": "95% percentile, 10,000 resamples over queries, seed 20261208; differences paired by query",
    "check": "hole@10_div_returned and its CI reproduce the local results/stage3_holes.json exactly",
    "collections": out}, indent=1))
print("written")
