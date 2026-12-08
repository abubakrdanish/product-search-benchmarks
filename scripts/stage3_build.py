"""Stage 3 build: BM25 (Pyserini) and dense (all-MiniLM-L12-v2) indexes and top-100 runs.

Usage: stage3_build.py {wands|esci|trec}
Fixed by criteria/stage3_criteria.md sections 1-2. Outputs (all gitignored):
  indexes/bm25-<c>/              Lucene index
  data/derived/emb/<c>.npy       float32 L2-normalised document embeddings (+ <c>.ids.json)
  runs/stage3/<c>-<year?>-{bm25,dense}.run (+ .meta.json)
  logs/stage3_build_<c>.json     timings, model/version info, MPS-vs-CPU check
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
# Override any shell JAVA_HOME: the Android Studio JBR on this machine lacks jdk.incubator.vector.
os.environ["JAVA_HOME"] = str(ROOT / "tools/jdk21/Contents/Home")
os.environ["PATH"] = os.environ["JAVA_HOME"] + "/bin:" + os.environ["PATH"]
from psb import data, evalkit as ek  # noqa: E402

SEED = 20261208
MODEL = "sentence-transformers/all-MiniLM-L12-v2"
C = sys.argv[1]
log = {"collection": C, "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

if C == "wands":
    docs, qsets = data.wands()[0], {"wands": data.wands(with_docs=False)[1]}
elif C == "esci":
    docs, qsets = data.esci_small()[0], {"esci": data.esci_small(with_docs=False)[1]}
elif C == "trec":
    docs = data.trec_corpus()
    qsets = {"trec23": data.trec(2023, with_docs=False)[1], "trec24": data.trec(2024, with_docs=False)[1]}
else:
    raise SystemExit("collection must be wands, esci or trec")
# Clarification 1 (criteria/stage3_criteria.md): empty-text documents are excluded from both systems.
n_before = len(docs)
docs = [(d, t) for d, t in docs if t.strip()]
log["dropped_empty_text_docs"] = n_before - len(docs)
ids = [d for d, _ in docs]
assert len(set(ids)) == len(ids), "duplicate docids"
log["n_docs"] = len(docs)
log["n_queries"] = {k: len(v) for k, v in qsets.items()}
print(log, flush=True)

# ---------------------------------------------------------------- BM25 index
inp = ROOT / f"data/derived/pyserini_input/{C}"
idx = ROOT / f"indexes/bm25-{C}"
if not idx.exists():
    inp.mkdir(parents=True, exist_ok=True)
    with open(inp / "docs.jsonl", "w") as f:
        for d, t in docs:
            f.write(json.dumps({"id": d, "contents": t}) + "\n")
    t0 = time.time()
    subprocess.run([sys.executable, "-m", "pyserini.index.lucene", "--collection", "JsonCollection",
                    "--input", str(inp), "--index", str(idx), "--generator", "DefaultLuceneDocumentGenerator",
                    "--threads", "8"], check=True)
    log["bm25_index_s"] = round(time.time() - t0, 1)
from pyserini.search.lucene import LuceneSearcher  # noqa: E402

searcher = LuceneSearcher(str(idx))
searcher.set_bm25(0.9, 0.4)
assert searcher.num_docs == len(docs), (searcher.num_docs, len(docs))
out = ROOT / "runs/stage3"
out.mkdir(parents=True, exist_ok=True)
for name, qs in qsets.items():
    qids = list(qs)
    t0 = time.time()
    res = searcher.batch_search([qs[q] for q in qids], qids, k=100, threads=8)
    hits = {q: [h.docid for h in res[q]] for q in qids}
    log[f"bm25_search_{name}_s"] = round(time.time() - t0, 1)
    ek.write_served_run(out / f"{name}-bm25.run", hits, f"bm25-{name}",
                        {"system": "bm25", "k1": 0.9, "b": 0.4, "collection": name, "k": 100})

# ---------------------------------------------------------------- dense
import torch  # noqa: E402
from sentence_transformers import SentenceTransformer  # noqa: E402

emb_dir = ROOT / "data/derived/emb"
emb_dir.mkdir(parents=True, exist_ok=True)
E_path = emb_dir / f"{C}.npy"
dev = "mps" if torch.backends.mps.is_available() else "cpu"
model = SentenceTransformer(MODEL, device=dev)
log["dense"] = {"model": MODEL, "device": dev, "max_seq_length": model.max_seq_length}
texts = [t for _, t in docs]
if not E_path.exists():
    t0 = time.time()
    E = model.encode(texts, batch_size=256, normalize_embeddings=True, convert_to_numpy=True,
                     show_progress_bar=False).astype(np.float32)
    log["dense_encode_s"] = round(time.time() - t0, 1)
    np.save(E_path, E)
    (emb_dir / f"{C}.ids.json").write_text(json.dumps(ids))
E = np.load(E_path)
assert E.shape[0] == len(ids)

# MPS-vs-CPU check (criteria 2)
rng = np.random.default_rng(SEED)
sample = rng.choice(len(ids), size=min(200, len(ids)), replace=False)
cpu = SentenceTransformer(MODEL, device="cpu")
Ec = cpu.encode([texts[i] for i in sample], batch_size=64, normalize_embeddings=True, convert_to_numpy=True)
order = np.argsort(ids, kind="stable")  # docid-ascending tie-break helper
rank_of_id = np.empty(len(ids), dtype=np.int64)
rank_of_id[order] = np.arange(len(ids))
for name, qs in qsets.items():
    qids = list(qs)
    Q = model.encode([qs[q] for q in qids], batch_size=256, normalize_embeddings=True, convert_to_numpy=True).astype(np.float32)
    Qc = cpu.encode([qs[q] for q in qids], batch_size=64, normalize_embeddings=True, convert_to_numpy=True)
    diff = np.abs(Q @ E[sample].T - Qc @ Ec.T)
    ok = float((diff.max(axis=1) < 1e-4).mean())
    log[f"mps_cpu_check_{name}"] = {"share_queries_all_within_1e-4": ok, "max_abs_diff": float(diff.max())}
    t0 = time.time()
    hits = {}
    for s in range(0, len(qids), 256):
        S = Q[s:s + 256] @ E.T
        top = np.argpartition(-S, 200, axis=1)[:, :200]
        for r, q in enumerate(qids[s:s + 256]):
            cand = top[r]
            key = np.lexsort((rank_of_id[cand], -S[r, cand]))  # score desc, then docid asc
            hits[q] = [ids[cand[i]] for i in key[:100]]
    log[f"dense_search_{name}_s"] = round(time.time() - t0, 1)
    ek.write_served_run(out / f"{name}-dense.run", hits, f"dense-{name}",
                        {"system": "dense", "model": MODEL, "collection": name, "k": 100})
log["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
(ROOT / f"logs/stage3_build_{C}.json").write_text(json.dumps(log, indent=1))
print(json.dumps(log, indent=1))
