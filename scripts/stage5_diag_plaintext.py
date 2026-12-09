"""Stage 5 diagnostic under PREREGISTRATION.md Amendment 1 (POST-HOC, 2026-12-09).

all-MiniLM-L12-v2 on the pyserini-simple collection, with each document's text = title + " " + text parsed out of the
JSON wrapper in `contents`. Model defaults, nothing tuned; exact search, top 100, ties by docid ascending; 186 topics.
Documents whose parsed text is empty after stripping are excluded (as Stage 3 clarification 1).

Outputs: data/derived/emb/trec-pyserini-simple-plaintext.npy (+ .ids.json), runs/stage5/trec23-dense-plaintext.run,
         logs/stage5_diag_plaintext.json, and a separate entry `diagnostic_amendment1` in results/stage5_gate.json.
"""
import gzip
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from psb import data, evalkit as ek  # noqa: E402

SEED, BOOT = 20261208, 10_000
MODEL, REV = "sentence-transformers/all-MiniLM-L12-v2", "a50ef00143b4d5391434df20ae11632588ac25be"
COLL = ROOT / "data/pyserini-simple/collection.jsonl.gz"
COLL_SHA = "d7f46d94938dc880281c6206ffd350d0c1a2d3e2af7732a8f99d1d28578162b6"
QRELS = ROOT / "data/raw/trec/2023-product-qrels.txt"
TARGET, TOL = 0.5288, 0.02
RUN = ROOT / "runs/stage5/trec23-dense-plaintext.run"
LOG = ROOT / "logs/stage5_diag_plaintext.json"
log = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
       "governed_by": "PREREGISTRATION.md Amendment 1 (POST-HOC), sha256 cd6c9790…"}


def save_log():
    LOG.write_text(json.dumps(log, indent=1))


sha = subprocess.run(["shasum", "-a", "256", str(COLL)], capture_output=True, text=True, check=True).stdout.split()[0]
assert sha == COLL_SHA, sha
_, queries, _ = data.trec(2023, with_docs=False)  # qrels used only to select the 186 topics, as in the gate
qids = sorted(queries, key=int)
assert len(qids) == 186

ids, texts, n_all = [], [], 0
with gzip.open(COLL, "rt") as f:
    for line in f:
        d = json.loads(line)
        n_all += 1
        inner = json.loads(d["contents"])
        t = ((inner.get("title") or "") + " " + (inner.get("text") or "")).strip()
        if t:
            ids.append(str(d["id"]))
            texts.append(t)
log.update({"n_docs_collection": n_all, "n_docs_encoded": len(ids), "n_excluded_empty": n_all - len(ids)})
save_log()
print(log, flush=True)

import torch  # noqa: E402
from sentence_transformers import SentenceTransformer  # noqa: E402

dev = "mps" if torch.backends.mps.is_available() else "cpu"
model = SentenceTransformer(MODEL, device=dev, revision=REV)
log["dense"] = {"model": MODEL, "revision": REV, "device": dev, "max_seq_length": model.max_seq_length,
                "pooling": getattr(model[1], "pooling_mode", None), "normalised": True}
E_path = ROOT / "data/derived/emb/trec-pyserini-simple-plaintext.npy"
if not E_path.exists():
    t0 = time.time()
    E = model.encode(texts, batch_size=256, normalize_embeddings=True, convert_to_numpy=True,
                     show_progress_bar=False).astype(np.float32)
    log["dense_encode_s"] = round(time.time() - t0, 1)
    np.save(E_path, E)
    (E_path.parent / "trec-pyserini-simple-plaintext.ids.json").write_text(json.dumps(ids))
    save_log()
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
top = np.argpartition(-S, 200, axis=1)[:, :200]
hits = {}
for r, q in enumerate(qids):
    cand = top[r]
    key = np.lexsort((rank_of_id[cand], -S[r, cand]))
    hits[q] = [ids[cand[i]] for i in key[:100]]
ek.write_served_run(RUN, hits, "dense-plaintext", {"system": "dense", "model": MODEL, "revision": REV,
                                                   "text": "title + ' ' + text parsed from contents", "k": 100})

vals = ek.trec_eval_per_topic(QRELS, RUN, "nDCG@10", qids)
arr = np.array([float(vals[q]) for q in qids])
b = arr[np.random.default_rng(SEED).integers(0, len(arr), size=(BOOT, len(arr)))].mean(1)
m = float(arr.mean())
_, _, qrels = data.trec(2023, with_docs=False)
hole = float(np.mean([sum(d not in qrels[q] for d in hits[q][:10]) / 10 for q in qids]))
within = abs(m - TARGET) <= TOL
entry = {
    "governed_by": "PREREGISTRATION.md Amendment 1 (POST-HOC), sha256 cd6c979055edb0f4f87268da656fdcb46d3c329131e0d550bc642c46de6adca8",
    "system": "all-MiniLM-L12-v2, text = title + ' ' + text parsed out of the JSON wrapper; model defaults",
    "run": "runs/stage5/trec23-dense-plaintext.run", "ndcg@10": m, "target": TARGET, "delta": m - TARGET,
    "tolerance": TOL, "within_tolerance": within,
    "interpretation": "gap explained by input format" if within else "gap unexplained",
    "ci95_context_only": [float(np.quantile(b, .025)), float(np.quantile(b, .975))],
    "hole@10": hole, "n_topics": len(qids), "n_docs_encoded": len(ids),
    "encode_s": log.get("dense_encode_s"),
}
log["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
save_log()
p = ROOT / "results/stage5_gate.json"
res = json.loads(p.read_text())
res["diagnostic_amendment1"] = entry
res["gate"]["amendment"] = ("PREREGISTRATION.md Amendment 1 (POST-HOC, 2026-12-09), sha256 cd6c9790…: STOP verdict "
                            "stands as recorded; project continues to Stage 6 by the amendment's decision")
p.write_text(json.dumps(res, indent=1))
print(f"plaintext dense nDCG@10 {m:.4f}  target {TARGET}  delta {m - TARGET:+.4f}  -> {entry['interpretation']}", flush=True)
print(json.dumps(entry, indent=1))
