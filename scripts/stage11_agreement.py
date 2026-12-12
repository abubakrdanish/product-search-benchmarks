"""Stage 11 follow-up (owner request, after the timed run): untimed list agreement with the run files.

For every system whose timed top-100 lists were not all identical to the run files (results/stage11_cost.json),
regenerate the lists with exactly the retrieval code of scripts/stage11_cost.py (its helper section is loaded from
that file, not copied) and report, against the run file: share identical at top 100 (a check on the timed value),
share identical at top 10, and the rank where the lists first differ (lowest, and the median over differing
queries). No timing. Adds an "agreement" block to results/stage11_cost.json.
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["JAVA_HOME"] = str(ROOT / "tools/jdk21/Contents/Home")
os.environ["PATH"] = os.environ["JAVA_HOME"] + "/bin:" + os.environ["PATH"]
import torch  # noqa: E402
from pyserini.search.lucene import LuceneSearcher  # noqa: E402
from sentence_transformers import SentenceTransformer  # noqa: E402

from psb import data  # noqa: E402

SRC = (ROOT / "scripts/stage11_cost.py").read_text()
ns = {"np": np, "os": os, "Path": Path, "torch": torch, "LuceneSearcher": LuceneSearcher,
      "SentenceTransformer": SentenceTransformer}
exec(SRC[SRC.index("MODELS = {"):SRC.index("ORDER = [")], ns)  # MODELS, ALPHA
exec(SRC[SRC.index("# ======================================================================== helpers"):SRC.index("def time_system")], ns)
MODELS, ALPHA = ns["MODELS"], ns["ALPHA"]
read_run = ns["read_run"]
SEED, N_TIMED = 20261208, 1000

RES_P = ROOT / "results/stage11_cost.json"
R = json.loads(RES_P.read_text())


def first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i + 1
    return None if len(a) == len(b) else min(len(a), len(b)) + 1


def compare(fn, texts, keys, ref):
    fd, same100, same10 = [], 0, 0
    for t, k in zip(texts, keys):
        out, r = fn(t), ref.get(k, [])
        same100 += out == r
        same10 += out[:10] == r[:10]
        f = first_diff(out, r)
        if f is not None:
            fd.append(f)
    n = len(texts)
    return {"n_queries": n, "identical_top100_share": same100 / n, "identical_top10_share": same10 / n,
            "n_differing": len(fd), "first_diff_rank_lowest": min(fd) if fd else None,
            "first_diff_rank_median": float(np.median(fd)) if fd else None,
            "first_diff_rank_le10": int(sum(f <= 10 for f in fd))}


_, eq, _ = data.esci_small(with_docs=False)
perm = [str(x) for x in np.random.default_rng(SEED).permutation(sorted(eq, key=int))]
E_SAMPLE = perm[:N_TIMED]
_, t3q, _ = data.trec(2023, with_docs=False)
_, t4q, _ = data.trec(2024, with_docs=False)
T_KEYS = [("trec23", q) for q in sorted(t3q, key=int)] + [("trec24", q) for q in sorted(t4q, key=int)]

AG = {"note": "untimed re-generation with the stage11_cost.py retrieval code; compared with the Stage 3/6/7 run files",
      "esci": {}, "trec": {}}
for c in ("esci", "trec"):
    if c == "esci":
        texts, keys = [eq[q] for q in E_SAMPLE], E_SAMPLE
        REF = {D: read_run(ROOT / f"runs/stage6/esci-{D}.run") for D in MODELS}
        REF |= {f"H-{k}-{D}": read_run(ROOT / f"runs/stage7/esci-H-{k}-{D}.run") for D in MODELS for k in ("RRF", "WSF")}
    else:
        texts = [(t3q if y == "trec23" else t4q)[q] for y, q in T_KEYS]
        keys = [f"{y}:{q}" for y, q in T_KEYS]
        REF = {}
        for D in MODELS:
            REF[D] = {}
            for y in ("trec23", "trec24"):
                REF[D].update({f"{y}:{q}": v for q, v in read_run(ROOT / f"runs/stage6/{y}-{D}.run").items()})
    ids = json.loads((ROOT / f"data/derived/emb/{c}.ids.json").read_text())
    rank_of_id = np.empty(len(ids), dtype=np.int64)
    rank_of_id[np.argsort(ids, kind="stable")] = np.arange(len(ids))
    bm = ns["Bm25"](ROOT / f"indexes/bm25-{c}")
    for D in MODELS:
        if D == "D1":
            files = [ROOT / f"data/derived/emb/{c}.npy"]
        else:
            files = sorted((ROOT / f"data/derived/emb6/{D}/{c}").glob("chunk_[0-9]*.npy"))
        E = np.ascontiguousarray(np.concatenate([np.load(p) for p in files]).astype(np.float32, copy=False))
        cpu = ns["DenseCPU"](D, E, ids, rank_of_id)
        systems = {f"{D}/cpu": cpu}
        if c == "esci":
            systems[f"H-RRF-{D}/cpu"] = ns["hybrid"]("RRF", bm, cpu, ALPHA[D])
            systems[f"H-WSF-{D}/cpu"] = ns["hybrid"]("WSF", bm, cpu, ALPHA[D])
        for name, fn in systems.items():
            s = name.split("/")[0]
            AG[c][name] = compare(fn, texts, keys, REF[s])
            print(time.strftime("%H:%M:%S"), c, name, AG[c][name], flush=True)
        del cpu, systems
        mps = ns["DenseMPS"](D, E, ids, rank_of_id)
        AG[c][f"{D}/mps"] = compare(mps, texts, keys, REF[D])
        print(time.strftime("%H:%M:%S"), c, f"{D}/mps", AG[c][f"{D}/mps"], flush=True)
        del mps, E
        torch.mps.empty_cache()

# check: the re-generated top-100 share should equal the timed run's share
for c in ("esci", "trec"):
    for name, v in AG[c].items():
        s, dev = name.split("/")
        timed = R["results"][c][s][f"latency_{dev}"]["identical_to_run_file_share"]
        v["timed_run_top100_share"] = timed
        v["matches_timed_run"] = abs(timed - v["identical_top100_share"]) < 1e-12
R["agreement"] = AG
RES_P.write_text(json.dumps(R, indent=1))
print("written; all match timed run:", all(v["matches_timed_run"] for c in ("esci", "trec") for v in AG[c].values()))
