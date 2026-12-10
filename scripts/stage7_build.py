"""Stage 7: L2 (title-only BM25), alpha tuning on the WANDS tuning fold, then hybrids. Run files only.

Fixed by criteria/stage7_criteria.md. Usage:
  stage7_build.py prep      L2 indexes/runs, L1 raw scores + L1/L2 rerank runs, Dk raw scores, alpha tuning
  stage7_build.py hybrids   H-RRF-Dk and H-WSF-Dk with the locked alphas (only after results/stage7_alpha.json is hashed)
"""
import gzip
import json
import os
import pickle
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["JAVA_HOME"] = str(ROOT / "tools/jdk21/Contents/Home")
os.environ["PATH"] = os.environ["JAVA_HOME"] + "/bin:" + os.environ["PATH"]
from psb import data, evalkit as ek  # noqa: E402

PHASE = sys.argv[1]
SEED = 20261208
ALPHAS = [round(a / 10, 1) for a in range(11)]
MODELS = {
    "D1": ("sentence-transformers/all-MiniLM-L12-v2", "a50ef00143b4d5391434df20ae11632588ac25be", True),
    "D2": ("sentence-transformers/msmarco-distilbert-base-tas-b", "b12d9352e776979147078a8975a4885042984fd1", False),
    "D3": ("sentence-transformers/multi-qa-MiniLM-L6-cos-v1", "b207367332321f8e44f96e224ef15bc607f4dbf0", True),
}
OUT = ROOT / "runs/stage7"
(OUT / "alpha").mkdir(parents=True, exist_ok=True)
CACHE = ROOT / "data/derived/stage7"
CACHE.mkdir(parents=True, exist_ok=True)
LOG = ROOT / f"logs/stage7_{PHASE}.json"
log = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "criteria": "criteria/stage7_criteria.md"}
SETS = {"wands": "wands", "esci": "esci", "trec23": "trec", "trec24": "trec"}  # query set -> corpus


def save():
    LOG.write_text(json.dumps(log, indent=1))


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def qsets():
    _, wq, wr = data.wands(with_docs=False)
    _, eq, er = data.esci_small(with_docs=False)
    _, t3q, t3r = data.trec(2023, with_docs=False)
    _, t4q, t4r = data.trec(2024, with_docs=False)
    return {"wands": (wq, wr), "esci": (eq, er), "trec23": (t3q, t3r), "trec24": (t4q, t4r)}


def read_run(p):
    h = {}
    for line in open(p):
        q, _, d, r, _, _ = line.split()
        h.setdefault(q, []).append((int(r), d))
    return {q: [d for _, d in sorted(v)] for q, v in h.items()}


def fold():
    qids = sorted(data.wands(with_docs=False)[1], key=int)
    return [str(x) for x in np.random.default_rng(SEED).permutation(qids)[:120]]


def order_desc(scores):
    """scores: {docid: score} -> docids by score desc, docid asc."""
    return [d for d, _ in sorted(scores.items(), key=lambda x: (-x[1], x[0]))]


def minmax(scores):
    if not scores:
        return {}
    v = np.array(list(scores.values()), dtype=np.float64)
    lo, hi = v.min(), v.max()
    if hi == lo:
        return {d: 1.0 for d in scores}
    return {d: (s - lo) / (hi - lo) for d, s in scores.items()}


def wsf(bm, dn, alpha, k=100):
    b, d = minmax(bm), minmax(dn)
    fused = {x: alpha * d.get(x, 0.0) + (1 - alpha) * b.get(x, 0.0) for x in set(b) | set(d)}
    return order_desc(fused)[:k]


def rrf(bm_order, dn_order, k=100, c=60):
    s = {}
    for lst in (bm_order, dn_order):
        for r, x in enumerate(lst, 1):
            s[x] = s.get(x, 0.0) + 1.0 / (c + r)
    return order_desc(s)[:k]


# ======================================================================== prep
if PHASE == "prep":
    from pyserini.index.lucene import LuceneIndexReader
    from pyserini.search.lucene import LuceneSearcher

    QS = qsets()
    # ---------------- titles for L2 (same document set as L1: non-empty title + description)
    def titles(c):
        if c == "wands":
            p = pd.read_csv(ROOT / "data/raw/wands/product.csv", sep="\t")
            return {str(r.product_id): (data._s(r.product_name), data.text_of(r.product_name, r.product_description))
                    for r in p.itertuples()}
        if c == "esci":
            docs = dict(data.esci_small()[0])
            pr = pd.read_parquet(ROOT / "data/raw/esci/shopping_queries_dataset_products.parquet",
                                 columns=["product_id", "product_title", "product_locale"])
            pr = pr[(pr.product_locale == "us") & pr.product_id.isin(docs)].drop_duplicates("product_id")
            return {r.product_id: (data._s(r.product_title), docs[r.product_id]) for r in pr.itertuples()}
        out = {}
        with gzip.open(ROOT / "data/raw/trec/corpus-simple.jsonl.gz", "rt") as f:
            for line in f:
                d = json.loads(line)
                out[str(d["docid"])] = (data._s(d["title"]), data.text_of(d["title"], d["text"]))
        return out

    log["L2"] = {}
    for c in ("wands", "esci", "trec"):
        idx = ROOT / f"indexes/bm25-title-{c}"
        if not idx.exists():
            T = titles(c)
            inp = ROOT / f"data/derived/pyserini_input/title-{c}"
            inp.mkdir(parents=True, exist_ok=True)
            n_set = n_empty_title = 0
            with open(inp / "docs.jsonl", "w") as f:
                for d, (title, full) in T.items():
                    if not full.strip():
                        continue  # same document set as L1
                    n_set += 1
                    n_empty_title += not title.strip()
                    f.write(json.dumps({"id": d, "contents": title.strip()}) + "\n")
            t0 = time.time()
            subprocess.run([sys.executable, "-m", "pyserini.index.lucene", "--collection", "JsonCollection",
                            "--input", str(inp), "--index", str(idx), "--generator",
                            "DefaultLuceneDocumentGenerator", "--threads", "8"], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            log["L2"][c] = {"docs_in_set": n_set, "empty_title_skipped": n_empty_title,
                            "index_s": round(time.time() - t0, 1)}
        s = LuceneSearcher(str(idx))
        log["L2"].setdefault(c, {})["index_num_docs"] = s.num_docs
        log["L2"][c]["index_bytes"] = sum(p.stat().st_size for p in idx.rglob("*") if p.is_file())
        save()
        say("L2 index", c, log["L2"][c])

    raw = {}  # raw[(system, set)] = {qid: {docid: score}} for top-100 retrieval lists
    # ---------------- L1 (re-search for raw scores; assert = Stage 3) and L2 retrieval
    for name, c in SETS.items():
        queries, _ = QS[name]
        qids = sorted(queries, key=int)
        for sysname, idxname in (("L1", f"bm25-{c}"), ("L2", f"bm25-title-{c}")):
            s = LuceneSearcher(str(ROOT / "indexes" / idxname))
            s.set_bm25(0.9, 0.4)
            t0 = time.time()
            res = s.batch_search([queries[q] for q in qids], qids, k=100, threads=8)
            raw[(sysname, name)] = {q: {h.docid: float(h.score) for h in res[q]} for q in qids}
            hits = {q: [h.docid for h in res[q]] for q in qids}
            log.setdefault("search_s", {})[f"{sysname}-{name}"] = round(time.time() - t0, 2)
            if sysname == "L1":
                s3 = read_run(ROOT / f"runs/stage3/{name}-bm25.run")
                bad = [q for q in qids if s3.get(q, []) != hits[q]]
                log.setdefault("assert_L1_equals_stage3", {})[name] = len(bad)
                assert not bad, f"L1 re-search differs from Stage 3 on {name}: {bad[:5]}"
            else:
                ek.write_served_run(OUT / f"{name}-L2.run", hits, f"L2-{name}",
                                    {"system": "L2", "text": "title only", "k1": 0.9, "b": 0.4, "k": 100})
        say("BM25 lists", name)
    save()

    # ---------------- L1 and L2 rerank (WANDS, ESCI)
    rr_raw = {}  # rr_raw[(system, set)] = {qid: {docid: score}} over judged lists
    for name in ("wands", "esci"):
        queries, qrels = QS[name]
        qids = sorted(queries, key=int)
        for sysname, idxname in (("L1", f"bm25-{name}"), ("L2", f"bm25-title-{name}")):
            reader = LuceneIndexReader(str(ROOT / "indexes" / idxname))
            t0 = time.time()
            sc, missing = {}, 0
            for q in qids:
                sc[q] = {}
                for d in sorted(qrels.get(q, {})):
                    try:
                        v = reader.compute_query_document_score(d, queries[q])
                    except Exception:
                        v = None
                    if v is None:
                        v, missing = 0.0, missing + 1
                    sc[q][d] = float(v)
            rr_raw[(sysname, name)] = sc
            log.setdefault("rerank", {})[f"{sysname}-{name}"] = {"s": round(time.time() - t0, 1),
                                                                 "judged_docs_scored_0_missing": missing}
            orders = {q: order_desc(sc[q]) for q in qids}
            ek.write_served_run(OUT / f"{name}-rerank-{sysname}.run", orders, f"{sysname}-rerank-{name}",
                                {"system": sysname, "definition": "rerank judged list (R-full, R-10)"})
            if sysname == "L1" and name == "esci":
                s3 = read_run(ROOT / "runs/stage3/esci-rerank-bm25.run")
                bad = [q for q in qids if q in s3 and s3[q] != orders[q]]
                log["assert_L1_rerank_esci_equals_stage3"] = len(bad)
                assert not bad, f"ESCI L1 rerank differs from Stage 3: {bad[:5]}"
            say("rerank", sysname, name, log["rerank"][f"{sysname}-{name}"])
    save()

    # ---------------- Dk raw scores (exact search re-run; assert = Stage 6), and Dk rerank scores
    import torch
    from sentence_transformers import SentenceTransformer
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    ids = {c: json.loads((ROOT / f"data/derived/emb/{c}.ids.json").read_text()) for c in ("wands", "esci", "trec")}
    for D, (mname, rev, norm) in MODELS.items():
        model = SentenceTransformer(mname, device=dev, revision=rev)
        model.max_seq_length = 128
        for c in ("wands", "esci", "trec"):
            if D == "D1":
                E = np.load(ROOT / f"data/derived/emb/{c}.npy")
            else:
                d = ROOT / f"data/derived/emb6/{D}/{c}"
                E = np.concatenate([np.load(p) for p in sorted(d.glob("chunk_[0-9]*.npy"))])
            I = ids[c]
            assert E.shape[0] == len(I)
            order = np.argsort(I, kind="stable")
            rank_of_id = np.empty(len(I), dtype=np.int64)
            rank_of_id[order] = np.arange(len(I))
            row = {x: i for i, x in enumerate(I)}
            for name in [n for n, cc in SETS.items() if cc == c]:
                queries, qrels = QS[name]
                qids = sorted(queries, key=int)
                Q = model.encode([queries[q] for q in qids], batch_size=256, normalize_embeddings=norm,
                                 convert_to_numpy=True, show_progress_bar=False).astype(np.float32)
                lists = {}
                for s0 in range(0, len(qids), 256):
                    S = Q[s0:s0 + 256] @ E.T
                    top = np.argpartition(-S, 200, axis=1)[:, :200]
                    for r, q in enumerate(qids[s0:s0 + 256]):
                        cand = top[r]
                        key = np.lexsort((rank_of_id[cand], -S[r, cand]))[:100]
                        lists[q] = {I[cand[i]]: float(S[r, cand[i]]) for i in key}
                s6 = read_run(ROOT / f"runs/stage6/{name}-{D}.run")
                bad = [q for q in qids if s6[q] != order_desc(lists[q])]
                log.setdefault("assert_Dk_equals_stage6", {})[f"{name}-{D}"] = len(bad)
                assert not bad, f"{D} {name} differs from Stage 6: {bad[:5]}"
                raw[(D, name)] = lists
                if name in ("wands", "esci"):
                    rr_raw[(D, name)] = {q: {x: float(E[row[x]] @ Q[i]) for x in sorted(qrels.get(q, {}))}
                                         for i, q in enumerate(qids)}
                say("Dk lists", D, name)
            del E
    save()
    pickle.dump({"raw": raw, "rr_raw": rr_raw}, open(CACHE / "scores.pkl", "wb"))

    # ---------------- alpha tuning on the WANDS tuning fold only
    F = fold()
    wq, wr = QS["wands"]
    qp = ROOT / "data/derived/qrels/wands-tuning.qrels"
    qp.parent.mkdir(parents=True, exist_ok=True)
    ek.write_qrels({q: wr[q] for q in F}, qp)
    curves, chosen = {}, {}
    for D in MODELS:
        curve = {}
        for a in ALPHAS:
            run = {q: wsf(raw[("L1", "wands")][q], raw[(D, "wands")][q], a) for q in F}
            p = OUT / "alpha" / f"wands-tuning-WSF-{D}-a{a:.1f}.run"
            ek.write_served_run(p, run, f"WSF-{D}-a{a:.1f}", {"alpha": a, "tuning_fold_only": True})
            vals = ek.trec_eval_per_topic(qp, p, "nDCG@10", F)
            curve[f"{a:.1f}"] = round(float(np.mean([float(vals[q]) for q in F])), 6)
        best = max(curve.values())
        tied = [float(a) for a, v in curve.items() if v == best]
        pick = sorted(tied, key=lambda a: (abs(a - 0.5), a))[0]
        curves[D], chosen[D] = curve, pick
        say(D, "curve", curve, "-> alpha", pick, "(tied:", tied, ")")
    (ROOT / "results/stage7_alpha.json").write_text(json.dumps({
        "written_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "criteria": "criteria/stage7_criteria.md",
        "fold": "WANDS tuning fold, 120 queries (default_rng(20261208).permutation of sorted ids, first 120)",
        "metric": "mean nDCG@10, C-10, full WANDS judgments (Exact 2, Partial 1, Irrelevant 0), trec_eval 9.0.7 -c",
        "rule": "max mean (6 dp); ties -> alpha nearest 0.5; equal distance -> lower alpha",
        "note": "alpha 0.0 = min-max BM25 over L1's top 100 union; alpha 1.0 = Dk likewise (section 3: tuning shows L1 and Dk on these 120)",
        "curves": curves, "alpha": chosen}, indent=1))
    log["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save()
    say("prep done; hash results/stage7_alpha.json before running hybrids")

# ======================================================================== hybrids
elif PHASE == "hybrids":
    ap = ROOT / "results/stage7_alpha.json"
    h = subprocess.run(["shasum", "-a", "256", str(ap)], capture_output=True, text=True).stdout.split()[0]
    assert h in (ROOT / "logs/criteria_hashes.log").read_text(), "alpha file not hashed: refusing to build hybrids"
    alpha = json.loads(ap.read_text())["alpha"]
    log["alpha"], log["alpha_sha256"] = alpha, h
    C = pickle.load(open(CACHE / "scores.pkl", "rb"))
    raw, rr_raw = C["raw"], C["rr_raw"]
    QS = qsets()
    n = 0
    for D in MODELS:
        for name in SETS:
            qids = sorted(QS[name][0], key=int)
            bm, dn = raw[("L1", name)], raw[(D, name)]
            ek.write_served_run(OUT / f"{name}-H-RRF-{D}.run",
                                {q: rrf(order_desc(bm[q]), order_desc(dn[q])) for q in qids}, f"H-RRF-{D}-{name}",
                                {"system": f"H-RRF-{D}", "rrf_k": 60, "depth": 100})
            ek.write_served_run(OUT / f"{name}-H-WSF-{D}.run",
                                {q: wsf(bm[q], dn[q], alpha[D]) for q in qids}, f"H-WSF-{D}-{name}",
                                {"system": f"H-WSF-{D}", "alpha": alpha[D], "depth": 100})
            n += 2
            if name in ("wands", "esci"):
                b, d = rr_raw[("L1", name)], rr_raw[(D, name)]
                ek.write_served_run(OUT / f"{name}-rerank-H-RRF-{D}.run",
                                    {q: rrf(order_desc(b[q]), order_desc(d[q]), k=10**9) for q in qids},
                                    f"H-RRF-{D}-rerank-{name}", {"system": f"H-RRF-{D}", "definition": "rerank"})
                ek.write_served_run(OUT / f"{name}-rerank-H-WSF-{D}.run",
                                    {q: wsf(b[q], d[q], alpha[D], k=10**9) for q in qids},
                                    f"H-WSF-{D}-rerank-{name}", {"system": f"H-WSF-{D}", "alpha": alpha[D],
                                                                 "definition": "rerank"})
                n += 2
            say("hybrids", D, name)
    log["hybrid_runs_written"] = n
    log["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save()
    say("hybrids done:", n, "runs")
