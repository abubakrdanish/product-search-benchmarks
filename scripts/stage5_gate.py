"""Stage 5 harness gate: reproduce two TREC 2023 baselines on the organisers' pyserini-simple collection.

Fixed by criteria/stage5_criteria.md (and PREREGISTRATION.md section 7). Usage: stage5_gate.py
Inputs : data/pyserini-simple/collection.jsonl.gz, data/raw/trec/2023-test-queries.tsv, 2023-product-qrels.txt
Outputs: indexes/bm25-trec-pyserini-simple/, data/derived/emb/trec-pyserini-simple.npy (+ .ids.json),
         runs/stage5/trec23-{bm25,dense}-pyserini-simple.run, results/stage5_gate.json (aggregates only),
         logs/stage5_gate.json
"""
import gzip
import json
import os
import subprocess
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
MODEL, REV = "sentence-transformers/all-MiniLM-L12-v2", "a50ef00143b4d5391434df20ae11632588ac25be"
COLL = ROOT / "data/pyserini-simple/collection.jsonl.gz"
COLL_SHA = "d7f46d94938dc880281c6206ffd350d0c1a2d3e2af7732a8f99d1d28578162b6"
QRELS = ROOT / "data/raw/trec/2023-product-qrels.txt"
TARGET = {"bm25": ("BM25-pyserini-simple-collection", 0.6540, 0.005),
          "dense": ("simple-all-MiniLM-L12-v2-zero-shot", 0.5288, 0.02)}
OUT = ROOT / "runs/stage5"
OUT.mkdir(parents=True, exist_ok=True)
log = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "criteria": "criteria/stage5_criteria.md"}


BM25_ONLY = "--bm25-only" in sys.argv  # owner's pause (2026-12-08): BM25 now, dense later
LOG = ROOT / ("logs/stage5_gate_bm25only.json" if BM25_ONLY else "logs/stage5_gate.json")


def save_log():
    LOG.write_text(json.dumps(log, indent=1))


def evaluate(hits_by_system):
    """Criteria 4. Writes results/stage5_gate.json (aggregates only). A system not given is recorded as not run."""
    results = {}
    for system in ("bm25", "dense"):
        name, target, tol = TARGET[system]
        if system not in hits_by_system:
            results[system] = {"target_run": name, "target": target, "tolerance": tol, "status": "not run yet"}
            continue
        hits = hits_by_system[system]
        vals = ek.trec_eval_per_topic(QRELS, OUT / f"trec23-{system}-pyserini-simple.run", "nDCG@10", qids)
        arr = np.array([float(vals[q]) for q in qids])
        b = arr[np.random.default_rng(SEED).integers(0, len(arr), size=(BOOT, len(arr)))].mean(1)
        m = float(arr.mean())
        results[system] = {
            "target_run": name, "target": target, "tolerance": tol, "ndcg@10": m, "delta": m - target,
            "within_tolerance": abs(m - target) <= tol,
            "ci95_context_only": [float(np.quantile(b, .025)), float(np.quantile(b, .975))],
            "topics_with_results": sum(1 for q in qids if hits.get(q)), "n_topics": len(qids),
        }
        print(f"{system:5s} nDCG@10 {m:.4f}  target {target:.4f}  delta {m - target:+.4f}  "
              f"{'PASS' if abs(m - target) <= tol else 'MISS'} (tol {tol})", flush=True)
    log["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save_log()
    (ROOT / "results/stage5_gate.json").write_text(json.dumps({
        "written_utc": log["finished_utc"], "criteria": "criteria/stage5_criteria.md",
        "targets_source": "TREC 2023 overview, arXiv:2311.07861v2, Table 3",
        "collection": "trec-product-search/product-search-corpus data/pyserini-simple/collection.jsonl.gz, sha256 " + COLL_SHA,
        "eval": "trec_eval 9.0.7 -c -m ndcg_cut.10, 186 judged topics",
        "results": results}, indent=1))
    print(json.dumps(results, indent=1))


# ---------------------------------------------------------------- inputs
sha = subprocess.run(["shasum", "-a", "256", str(COLL)], capture_output=True, text=True, check=True).stdout.split()[0]
assert sha == COLL_SHA, f"collection sha256 mismatch: {sha}"
log["collection_sha256"] = sha
_, queries, qrels = data.trec(2023, with_docs=False)
qids = sorted(queries, key=int)
assert len(qids) == 186, len(qids)
log["n_topics"] = len(qids)

ids, texts = [], []
with gzip.open(COLL, "rt") as f:
    for line in f:
        d = json.loads(line)
        if d["contents"].strip():
            ids.append(str(d["id"]))
            texts.append(d["contents"])
assert len(set(ids)) == len(ids)
log["n_docs_nonempty_contents"] = len(ids)
print(log, flush=True)

# ---------------------------------------------------------------- BM25 (Pyserini defaults)
idx = ROOT / "indexes/bm25-trec-pyserini-simple"
if not idx.exists():
    t0 = time.time()
    subprocess.run([sys.executable, "-m", "pyserini.index.lucene", "--collection", "JsonCollection",
                    "--input", str(COLL.parent), "--index", str(idx), "--generator", "DefaultLuceneDocumentGenerator",
                    "--threads", "8"], check=True)
    log["bm25_index_s"] = round(time.time() - t0, 1)
from pyserini.search.lucene import LuceneSearcher  # noqa: E402

searcher = LuceneSearcher(str(idx))  # default BM25: k1 0.9, b 0.4
log["bm25_index_num_docs"] = searcher.num_docs
res = searcher.batch_search([queries[q] for q in qids], qids, k=100, threads=8)
bm25_hits = {q: [h.docid for h in res[q]] for q in qids}
ek.write_served_run(OUT / "trec23-bm25-pyserini-simple.run", bm25_hits, "bm25-pyserini-simple",
                    {"system": "bm25", "pyserini_defaults": True, "k1": 0.9, "b": 0.4, "k": 100})
save_log()
print("BM25 done", flush=True)
if BM25_ONLY:
    evaluate({"bm25": bm25_hits})
    sys.exit(0)

# ---------------------------------------------------------------- dense (model defaults, not tuned)
import torch  # noqa: E402
from sentence_transformers import SentenceTransformer  # noqa: E402

dev = "mps" if torch.backends.mps.is_available() else "cpu"
model = SentenceTransformer(MODEL, device=dev, revision=REV)
log["dense"] = {"model": MODEL, "revision": REV, "device": dev, "max_seq_length": model.max_seq_length,
                "pooling": str(getattr(model[1], "pooling_mode", None) or {k: v for k, v in vars(model[1]).items() if k.startswith("pooling_mode")}), "normalised": True}
E_path = ROOT / "data/derived/emb/trec-pyserini-simple.npy"
E_path.parent.mkdir(parents=True, exist_ok=True)
# Embedding reuse rule (criteria 3): only where contents is byte-identical to the Stage 3 text.
s3_ids = json.loads((ROOT / "data/derived/emb/trec.ids.json").read_text())
s3_text = {d: t for d, t in data.trec_corpus() if t.strip()}
s3_row = {d: i for i, d in enumerate(s3_ids)}
reuse = [i for i, (d, t) in enumerate(zip(ids, texts)) if d in s3_row and s3_text.get(d) == t]
log["dense_reused_from_stage3"] = len(reuse)
log["dense_encoded_fresh"] = len(ids) - len(reuse)
save_log()
if not E_path.exists():
    E = np.zeros((len(ids), model.get_sentence_embedding_dimension()), dtype=np.float32)
    if reuse:
        S3 = np.load(ROOT / "data/derived/emb/trec.npy", mmap_mode="r")
        E[reuse] = S3[[s3_row[ids[i]] for i in reuse]]
    fresh = sorted(set(range(len(ids))) - set(reuse))
    t0 = time.time()
    E[fresh] = model.encode([texts[i] for i in fresh], batch_size=256, normalize_embeddings=True,
                            convert_to_numpy=True, show_progress_bar=False).astype(np.float32)
    log["dense_encode_s"] = round(time.time() - t0, 1)
    np.save(E_path, E)
    (E_path.parent / "trec-pyserini-simple.ids.json").write_text(json.dumps(ids))
E = np.load(E_path)
assert E.shape[0] == len(ids)

rng = np.random.default_rng(SEED)
sample = rng.choice(len(ids), size=200, replace=False)
cpu = SentenceTransformer(MODEL, device="cpu", revision=REV)
Ec = cpu.encode([texts[i] for i in sample], batch_size=64, normalize_embeddings=True, convert_to_numpy=True)
Q = model.encode([queries[q] for q in qids], batch_size=256, normalize_embeddings=True, convert_to_numpy=True).astype(np.float32)
Qc = cpu.encode([queries[q] for q in qids], batch_size=64, normalize_embeddings=True, convert_to_numpy=True)
diff = np.abs(Q @ E[sample].T - Qc @ Ec.T)
log["mps_cpu_check"] = {"share_queries_all_within_1e-4": float((diff.max(axis=1) < 1e-4).mean()),
                        "max_abs_diff": float(diff.max())}
order = np.argsort(ids, kind="stable")
rank_of_id = np.empty(len(ids), dtype=np.int64)
rank_of_id[order] = np.arange(len(ids))
S = Q @ E.T
dense_hits = {}
top = np.argpartition(-S, 200, axis=1)[:, :200]
for r, q in enumerate(qids):
    cand = top[r]
    key = np.lexsort((rank_of_id[cand], -S[r, cand]))
    dense_hits[q] = [ids[cand[i]] for i in key[:100]]
ek.write_served_run(OUT / "trec23-dense-pyserini-simple.run", dense_hits, "dense-pyserini-simple",
                    {"system": "dense", "model": MODEL, "revision": REV, "k": 100})
save_log()

# ---------------------------------------------------------------- evaluation (criteria 4)
evaluate({"bm25": bm25_hits, "dense": dense_hits})
