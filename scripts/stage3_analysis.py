"""Stage 3 analysis: Hole@10 per system per collection, and ESCI task definitions with random floors.

Implements criteria/stage3_criteria.md sections 3-4. Reads runs/stage3/*.run and indexes/bm25-esci,
data/derived/emb/esci.npy. Writes results/stage3_holes.json and results/stage3_task_definitions.json
(aggregates and per-query metric values keyed by official query id; no text).
"""
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["JAVA_HOME"] = str(ROOT / "tools/jdk21/Contents/Home")
os.environ["PATH"] = os.environ["JAVA_HOME"] + "/bin:" + os.environ["PATH"]
from psb import data, evalkit as ek  # noqa: E402

SEED, BOOT = 20261208, 10_000
RUNS = ROOT / "runs/stage3"
ek.METRICS["nDCG"] = ("ndcg", [], "ndcg")


def read_run(p):
    hits = {}
    for line in open(p):
        q, _, d, r, _, _ = line.split()
        hits.setdefault(q, []).append((int(r), d))
    return {q: [d for _, d in sorted(v)] for q, v in hits.items()}


def mean_ci(x, rng):
    x = np.asarray(x, float)
    b = x[rng.integers(0, len(x), size=(BOOT, len(x)))].mean(1)
    return float(x.mean()), float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))


# ---------------------------------------------------------------- Hole@10 (criteria 3)
COLL = {
    "wands": lambda: data.wands(with_docs=False),
    "esci": lambda: data.esci_small(with_docs=False),
    "trec23": lambda: data.trec(2023, with_docs=False),
    "trec24": lambda: data.trec(2024, with_docs=False),
}
holes = {}
for name, load in COLL.items():
    _, queries, qrels = load()
    qids = sorted(queries, key=int)
    out = {"n_queries": len(qids)}
    per = {}
    for system in ("bm25", "dense"):
        run = read_run(RUNS / f"{name}-{system}.run")
        h, short = [], 0
        for q in qids:
            top = run.get(q, [])[:10]
            if len(top) < 10:
                short += 1
            judged = qrels.get(q, {})
            h.append(sum(1 for d in top if d not in judged) / len(top) if top else 1.0)
        per[system] = np.array(h)
        m, lo, hi = mean_ci(h, np.random.default_rng(SEED))
        counts = np.bincount(np.rint(per[system] * 10).astype(int), minlength=11)
        out[system] = {"hole@10": m, "ci": [lo, hi], "judged@10": 1 - m,
                       "queries_by_holes_0_to_10": counts.tolist(), "queries_with_fewer_than_10_results": short}
    d = per["dense"] - per["bm25"]
    m, lo, hi = mean_ci(d, np.random.default_rng(SEED))
    out["dense_minus_bm25"] = {"diff": m, "ci": [lo, hi]}
    out["per_query_hole@10"] = {s: dict(zip(qids, map(float, per[s]))) for s in per}
    holes[name] = out
    print(f"{name:7s} n={len(qids):5d}  BM25 hole@10 {out['bm25']['hole@10']:.3f}  dense {out['dense']['hole@10']:.3f}  "
          f"diff {m:+.3f} [{lo:+.3f},{hi:+.3f}]", flush=True)

(ROOT / "results/stage3_holes.json").write_text(json.dumps({
    "written_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "criteria": "criteria/stage3_criteria.md",
    "context_beir": "BEIR (Thakur et al. 2021, arXiv:2104.08663v4, Table 4), TREC-COVID: BM25 6.4%, ANCE 14.4%, "
                    "DPR 30.6%, TAS-B 31.8%",
    "collections": holes}, indent=1))

# ---------------------------------------------------------------- task definitions (criteria 4), ESCI
from pyserini.index.lucene import LuceneIndexReader  # noqa: E402
from sentence_transformers import SentenceTransformer  # noqa: E402

_, queries, _ = data.esci_small(with_docs=False)
qr = {g: data.esci_small(gains=g, with_docs=False)[2] for g in ("paper", "code")}
qids_all = sorted(queries, key=int)
DISC = [1 / math.log2(j + 1) for j in range(1, 1001)]


def idcg(gains, k):
    g = sorted(gains, reverse=True)[:k]
    return sum(x * DISC[i] for i, x in enumerate(g))


def floor(gains, n, k):
    """Exact E[nDCG@k] under uniformly random ordering of n items whose (nonzero) gains are listed."""
    ideal = idcg(gains, k)
    return (sum(gains) / n) * sum(DISC[:min(k, n)]) / ideal


# rerank scores, computed once
reader = LuceneIndexReader(str(ROOT / "indexes/bm25-esci"))
E = np.load(ROOT / "data/derived/emb/esci.npy")
eid = {d: i for i, d in enumerate(json.loads((ROOT / "data/derived/emb/esci.ids.json").read_text()))}
model = SentenceTransformer("sentence-transformers/all-MiniLM-L12-v2", device="cpu")
Q = model.encode([queries[q] for q in qids_all], batch_size=128, normalize_embeddings=True, convert_to_numpy=True)
rerank = {"bm25": {}, "dense": {}}
t0 = time.time()
for qi, q in enumerate(qids_all):
    cands = sorted(qr["paper"][q])  # product id ascending, the tie-break order
    b = [reader.compute_query_document_score(d, queries[q]) for d in cands]
    v = [float(Q[qi] @ E[eid[d]]) for d in cands]
    rerank["bm25"][q] = [d for _, d in sorted(zip([-x for x in b], cands))]
    rerank["dense"][q] = [d for _, d in sorted(zip([-x for x in v], cands))]
print(f"rerank scoring {time.time() - t0:.0f}s", flush=True)

qdir = ROOT / "data/derived/qrels"
qdir.mkdir(parents=True, exist_ok=True)
res = {"n_queries_test": len(qids_all)}
for g in ("paper", "code"):
    keep = [q for q in qids_all if any(x > 0 for x in qr[g][q].values())]
    res[f"excluded_no_positive_gain_{g}"] = len(qids_all) - len(keep)
    qpath = qdir / f"esci-small-test-{g}.qrels"
    ek.write_qrels({q: qr[g][q] for q in keep}, qpath)
    for system in ("bm25", "dense"):
        p = RUNS / f"esci-rerank-{system}.run"
        if not p.exists():
            ek.write_served_run(p, rerank[system], f"rerank-{system}", {"system": system, "definition": "rerank judged list"})
    defs = {
        "R-full": ("nDCG", "rerank", None),
        "R-10": ("nDCG@10", "rerank", 10),
        "C-10": ("nDCG@10", "catalogue", 10),
    }
    for dname, (metric, kind, k) in defs.items():
        row = {}
        fl = []
        for q in keep:
            gains = [x for x in qr[g][q].values() if x > 0]
            n = len(qr[g][q]) if kind == "rerank" else 482_105
            fl.append(floor(gains, n, k if k else n))
        row["random_floor"] = float(np.mean(fl))
        for system in ("bm25", "dense"):
            p = RUNS / (f"esci-rerank-{system}.run" if kind == "rerank" else f"esci-{system}.run")
            vals = ek.trec_eval_per_topic(qpath, p, metric, keep)
            arr = [float(vals[q]) for q in keep]
            m, lo, hi = mean_ci(arr, np.random.default_rng(SEED))
            row[system] = {"mean": m, "ci": [lo, hi]}
        res[f"{dname}|{g}"] = row
        print(f"{dname:7s} gains={g:5s} floor {row['random_floor']:.4f}  BM25 {row['bm25']['mean']:.4f}  "
              f"dense {row['dense']['mean']:.4f}", flush=True)

(ROOT / "results/stage3_task_definitions.json").write_text(json.dumps({
    "written_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "criteria": "criteria/stage3_criteria.md",
    "note": "our BM25 indexes title + description (Lucene, k1 0.9 b 0.4); several published figures use title only",
    "results": res}, indent=1))
