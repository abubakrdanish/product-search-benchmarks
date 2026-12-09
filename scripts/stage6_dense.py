"""Stage 6: dense runs D1-D3 on all collections. Run files and Hole@10 only; NO nDCG, nothing on the WANDS test fold.

Fixed by criteria/stage6_criteria.md. Usage: nice -n 10 .venv/bin/python scripts/stage6_dense.py
Resumable: encodes in 20,000-document chunks saved atomically under data/derived/emb6/<D>/<collection>/.
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from psb import data, evalkit as ek  # noqa: E402

SEED, BOOT, CHUNK, BATCH = 20261208, 10_000, 20_000, 256
MODELS = {
    "D1": ("sentence-transformers/all-MiniLM-L12-v2", "a50ef00143b4d5391434df20ae11632588ac25be", True),
    "D2": ("sentence-transformers/msmarco-distilbert-base-tas-b", "b12d9352e776979147078a8975a4885042984fd1", False),
    "D3": ("sentence-transformers/multi-qa-MiniLM-L6-cos-v1", "b207367332321f8e44f96e224ef15bc607f4dbf0", True),
}
S3_SECONDS = {"wands": 79.8, "esci": 841.8, "trec": 2502.6}   # Stage 3 D1 encode times (criteria 6)
FACTOR = {"D1": 1.0, "D2": 2.0, "D3": 0.5}
EMB6 = ROOT / "data/derived/emb6"
RUNS = ROOT / "runs/stage6"
RUNS.mkdir(parents=True, exist_ok=True)
LOG = ROOT / "logs/stage6_dense.json"
log = json.loads(LOG.read_text()) if LOG.exists() else {}
log.setdefault("runs", []).append({"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                   "nice": os.nice(0)})
cost = {}
rate = {}  # measured seconds per document, per model


def save():
    LOG.write_text(json.dumps(log, indent=1))


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


import torch  # noqa: E402
from sentence_transformers import SentenceTransformer  # noqa: E402

DEV = "mps" if torch.backends.mps.is_available() else "cpu"
_models = {}


def load(D, device=DEV):
    key = (D, device)
    if key not in _models:
        name, rev, _ = MODELS[D]
        m = SentenceTransformer(name, device=device, revision=rev)
        m.max_seq_length = 128
        cache = Path.home() / ".cache/huggingface/hub" / ("models--" + name.replace("/", "--")) / "snapshots"
        assert (cache / rev).is_dir(), f"{D}: snapshot {rev} not in cache"
        assert m.max_seq_length == 128
        log.setdefault("models", {})[D] = {"name": name, "revision": rev, "normalised": MODELS[D][2],
                                           "max_seq_length": m.max_seq_length,
                                           "modules": [type(x).__name__ for x in m],
                                           "pooling": getattr(m[1], "pooling_mode", None),
                                           "dim": m.get_embedding_dimension()}
        _models[key] = m
    return _models[key]


def enc(D, texts, device=DEV, bs=BATCH):
    return load(D, device).encode(texts, batch_size=bs, normalize_embeddings=MODELS[D][2], convert_to_numpy=True,
                                  show_progress_bar=False).astype(np.float32)


# ---------------------------------------------------------------- collections
def wands_fold():
    qids = sorted(data.wands(with_docs=False)[1], key=int)
    perm = np.random.default_rng(SEED).permutation(qids)
    return [str(x) for x in perm[:120]]


COLLS = {}


def coll(c):
    if c not in COLLS:
        if c == "wands":
            docs, q, qr = data.wands()
            qsets = {"wands": (q, qr)}
        elif c == "esci":
            docs, q, qr = data.esci_small()
            qsets = {"esci": (q, qr)}
        else:
            docs = data.trec_corpus()
            qsets = {"trec23": data.trec(2023, with_docs=False)[1:], "trec24": data.trec(2024, with_docs=False)[1:]}
        docs = [(d, t) for d, t in docs if t.strip()]
        COLLS[c] = (docs, qsets)
    return COLLS[c]


# ---------------------------------------------------------------- D1 reuse check (criteria 5)
def d1_reuse_ok(c, ids, texts):
    s3 = ROOT / f"data/derived/emb/{c}.npy"
    s3ids = json.loads((ROOT / f"data/derived/emb/{c}.ids.json").read_text())
    rec = {"ids_identical_in_order": s3ids == ids}
    if not rec["ids_identical_in_order"]:
        rec["ok"] = False
        return rec, None
    E = np.load(s3, mmap_mode="r")
    rng = np.random.default_rng(SEED)
    smp = np.sort(rng.choice(len(ids), size=min(500, len(ids)), replace=False))
    fresh = enc("D1", [texts[i] for i in smp], device="cpu", bs=64)
    rec["max_abs_diff_500"] = float(np.abs(fresh - E[smp]).max())
    norms = np.linalg.norm(np.asarray(E[smp]), axis=1)
    rec["max_norm_dev_500"] = float(np.abs(norms - 1).max())
    rec["ok"] = rec["max_abs_diff_500"] < 1e-4 and rec["max_norm_dev_500"] < 1e-3
    return rec, (np.load(s3) if rec["ok"] else None)


# ---------------------------------------------------------------- chunked encode (criteria 6)
def encode_collection(D, c, texts, remaining_s):
    d = EMB6 / D / c
    d.mkdir(parents=True, exist_ok=True)
    n_chunks = (len(texts) + CHUNK - 1) // CHUNK
    todo = [i for i in range(n_chunks) if not (d / f"chunk_{i:05d}.npy").exists()]
    per_doc = rate.get(D, S3_SECONDS[c] / len(texts) * FACTOR[D])
    est = per_doc * sum(min(CHUNK, len(texts) - i * CHUNK) for i in todo)
    say(f"ENCODE {D} {c}: {len(texts):,} docs, {n_chunks} chunks ({len(todo)} to do); "
        f"estimate {est / 60:.0f} min; total remaining incl. this ≈ {remaining_s / 60:.0f} min")
    for i in todo:
        part = texts[i * CHUNK:(i + 1) * CHUNK]
        t0 = time.time()
        E = enc(D, part)
        dt = time.time() - t0
        tmp = d / f"chunk_{i:05d}.tmp.npy"
        np.save(tmp, E)
        os.replace(tmp, d / f"chunk_{i:05d}.npy")
        (d / f"chunk_{i:05d}.json").write_text(json.dumps({"n": len(part), "encode_s": round(dt, 2)}))
        rate[D] = dt / len(part)
        say(f"  {D} {c} chunk {i + 1}/{n_chunks} {dt:.0f}s")
    E = np.concatenate([np.load(d / f"chunk_{i:05d}.npy") for i in range(n_chunks)])
    secs = sum(json.loads((d / f"chunk_{i:05d}.json").read_text())["encode_s"] for i in range(n_chunks))
    bytes_ = sum((d / f"chunk_{i:05d}.npy").stat().st_size for i in range(n_chunks))
    assert E.shape[0] == len(texts)
    return E, secs, bytes_


# ---------------------------------------------------------------- search and rerank (criteria 7, 8)
def search(E, Q, ids, rank_of_id, qids, k=100):
    hits = {}
    for s in range(0, len(qids), 256):
        S = Q[s:s + 256] @ E.T
        top = np.argpartition(-S, 2 * k, axis=1)[:, :2 * k]
        for r, q in enumerate(qids[s:s + 256]):
            cand = top[r]
            key = np.lexsort((rank_of_id[cand], -S[r, cand]))
            hits[q] = [ids[cand[i]] for i in key[:k]]
    return hits


def rerank(E, Q, row, qids, qrels):
    out = {}
    for qi, q in enumerate(qids):
        cands = sorted(qrels.get(q, {}))
        v = E[[row[d] for d in cands]] @ Q[qi]
        out[q] = [d for _, d in sorted(zip((-x for x in v.tolist()), cands))]
    return out


def hole_ci(run, qids, qrels):
    h = np.array([sum(1 for d in run[q][:10] if d not in qrels.get(q, {})) / 10 for q in qids])
    b = h[np.random.default_rng(SEED).integers(0, len(h), size=(BOOT, len(h)))].mean(1)
    return {"hole@10": float(h.mean()), "ci95": [float(np.quantile(b, .025)), float(np.quantile(b, .975))],
            "n_queries": len(qids)}


# ---------------------------------------------------------------- main
ORDER = [("wands", "D1"), ("wands", "D2"), ("wands", "D3"), ("esci", "D1"), ("esci", "D2"), ("esci", "D3"),
         ("trec", "D1"), ("trec", "D2"), ("trec", "D3")]
holes_path = ROOT / "results/stage6_holes.json"
cost_path = ROOT / "results/stage6_cost.json"
holes = json.loads(holes_path.read_text())["results"] if holes_path.exists() else {}
cost = json.loads(cost_path.read_text())["results"] if cost_path.exists() else {}
FOLD = wands_fold()
log["wands_tuning_fold_first5"] = FOLD[:5]


def remaining_estimate(from_idx):
    return sum(S3_SECONDS[c] * FACTOR[D] for c, D in ORDER[from_idx:]
               if not (D == "D1" and log.get("d1_reuse", {}).get(c, {}).get("ok")))


for idx, (c, D) in enumerate(ORDER):
    tag = f"{c}-{D}"
    if tag in cost:
        say(f"skip {tag}: done")
        continue
    docs, qsets = coll(c)
    ids = [d for d, _ in docs]
    texts = [t for _, t in docs]
    t_build = None
    E = None
    if D == "D1":
        rec, E = d1_reuse_ok(c, ids, texts)
        log.setdefault("d1_reuse", {})[c] = rec
        save()
        say(f"D1 reuse check {c}: {rec}")
        if E is not None:
            s3log = json.loads((ROOT / f"logs/stage3_build_{c}.json").read_text())
            t_build, bytes_ = s3log["dense_encode_s"], (ROOT / f"data/derived/emb/{c}.npy").stat().st_size
            build_note = "reused Stage 3 embeddings; time is the Stage 3 encode (not under nice)"
    if E is None:
        E, t_build, bytes_ = encode_collection(D, c, texts, remaining_estimate(idx))
        build_note = "encoded in Stage 6 under nice -n 10"
    order = np.argsort(ids, kind="stable")
    rank_of_id = np.empty(len(ids), dtype=np.int64)
    rank_of_id[order] = np.arange(len(ids))
    row = {d: i for i, d in enumerate(ids)}
    # MPS vs CPU check
    smp = np.random.default_rng(SEED).choice(len(ids), size=200, replace=False)
    Ec = enc(D, [texts[i] for i in smp], device="cpu", bs=64)
    rec_c = {"n_docs": len(ids), "dim": int(E.shape[1]), "matrix_bytes": int(bytes_), "encode_s": t_build,
             "build_note": build_note, "queries": {}}
    for name, (queries, qrels) in qsets.items():
        qids = sorted(queries, key=int)
        t0 = time.time()
        Q = enc(D, [queries[q] for q in qids])
        hits = search(E, Q, ids, rank_of_id, qids)
        rec_c["queries"][name] = {"n": len(qids), "query_encode_plus_search_s": round(time.time() - t0, 1)}
        Qc = enc(D, [queries[q] for q in qids], device="cpu", bs=64)
        diff = np.abs(Q @ E[smp].T - Qc @ Ec.T)
        tol = 1e-4 * (1 if MODELS[D][2] else 100)  # unnormalised D2 scores are ~100x larger
        log.setdefault("mps_cpu", {})[f"{name}-{D}"] = {"max_abs_diff": float(diff.max()),
                                                        "share_queries_within_tol": float((diff.max(1) < tol).mean()),
                                                        "tol": tol}
        ek.write_served_run(RUNS / f"{name}-{D}.run", hits, f"{D}-{name}",
                            {"system": D, "model": MODELS[D][0], "revision": MODELS[D][1], "k": 100})
        if name in ("wands", "esci"):
            rr = rerank(E, Q, row, qids, qrels)
            ek.write_served_run(RUNS / f"{name}-rerank-{D}.run", rr, f"{D}-rerank-{name}",
                                {"system": D, "definition": "rerank judged list (R-full, R-10)"})
        hq = FOLD if name == "wands" else qids  # WANDS: tuning fold only; nothing on the test fold
        holes.setdefault(name, {})[D] = hole_ci(hits, hq, qrels)
        say(f"{name} {D} Hole@10 {holes[name][D]['hole@10']:.3f} {holes[name][D]['ci95']} "
            f"(n={len(hq)}{', WANDS tuning fold' if name == 'wands' else ''})")
    cost[tag] = rec_c
    holes_path.write_text(json.dumps({"written_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                      "criteria": "criteria/stage6_criteria.md",
                                      "note": "Hole@10 only; no nDCG; WANDS = tuning fold (120) only", "results": holes},
                                     indent=1))
    cost_path.write_text(json.dumps({"written_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                     "criteria": "criteria/stage6_criteria.md",
                                     "note": "times under nice -n 10 on a machine not held quiet; not Stage 11 latency",
                                     "results": cost}, indent=1))
    save()
    del E
log["runs"][-1]["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
save()
say("Stage 6 done")
