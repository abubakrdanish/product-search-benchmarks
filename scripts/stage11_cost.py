"""Stage 11: cost (size, build time, latency), per criteria/stage11_criteria.md (sha256 5f8009e0...).

Operational only; no hypotheses, no quality metric. Latency is one machine and indicative only.
  python scripts/stage11_cost.py --check   # machine record + quiet-machine preconditions only; no timing
  python scripts/stage11_cost.py           # preconditions, then timing; refuses to time if any precondition fails
Writes results/stage11_cost.json (aggregates only) and logs/stage11_cost.json.
"""
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["JAVA_HOME"] = str(ROOT / "tools/jdk21/Contents/Home")
os.environ["PATH"] = os.environ["JAVA_HOME"] + "/bin:" + os.environ["PATH"]
from psb import data  # noqa: E402

CRIT = ROOT / "criteria/stage11_criteria.md"
CRIT_SHA = "5f8009e0e9859883e060dc892f407439a04f550cb92e4cc91994506200c770e3"
SEED, N_TIMED, N_WARM, REPEATS = 20261208, 1000, 50, 3
MODELS = {
    "D1": ("sentence-transformers/all-MiniLM-L12-v2", "a50ef00143b4d5391434df20ae11632588ac25be", True),
    "D2": ("sentence-transformers/msmarco-distilbert-base-tas-b", "b12d9352e776979147078a8975a4885042984fd1", False),
    "D3": ("sentence-transformers/multi-qa-MiniLM-L6-cos-v1", "b207367332321f8e44f96e224ef15bc607f4dbf0", True),
}
ALPHA = {"D1": 0.6, "D2": 0.5, "D3": 0.5}
ORDER = ["L1", "L2", "D1", "D2", "D3", "H-RRF-D1", "H-WSF-D1", "H-RRF-D2", "H-WSF-D2", "H-RRF-D3", "H-WSF-D3"]
CHECK_ONLY = "--check" in sys.argv
SMOKE = "--smoke" in sys.argv  # logic test only: 20 queries, 1 repeat, D1 only, no preconditions, writes nothing
if SMOKE:
    N_TIMED, N_WARM, REPEATS = 20, 2, 1

assert hashlib.sha256(CRIT.read_bytes()).hexdigest() == CRIT_SHA, "criteria file changed"
assert CRIT_SHA in (ROOT / "logs/criteria_hashes.log").read_text(), "criteria hash not logged"


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()


# ======================================================================== machine + preconditions
def top5():
    rows = sh(["ps", "-Ao", "pcpu=,comm=", "-r"]).splitlines()[:5]
    out = []
    for r in rows:
        pc, comm = r.strip().split(None, 1)
        out.append({"process": os.path.basename(comm), "cpu_pct": float(pc)})
    return out


def preconditions():
    batt = sh(["pmset", "-g", "batt"])
    lpm = [ln for ln in sh(["pmset", "-g"]).splitlines() if "lowpowermode" in ln]
    load1 = os.getloadavg()[0]
    mine = {str(os.getpid()), str(os.getppid())}  # this process and the shell that launched it
    others = set()
    for pat in ("scripts/stage", "pyserini", "java", "trec_eval"):
        others |= {p for p in sh(["pgrep", "-f", pat]).split() if p and p not in mine}
    others = sorted(others)
    c = {"ac_power": "AC Power" in batt.splitlines()[0] if batt else False,
         "low_power_mode_off": bool(lpm) and lpm[0].split()[-1] == "0",
         "load1_below_2": load1 < 2.0,
         "no_project_processes": not others}
    names = [os.path.basename(sh(["ps", "-o", "comm=", "-p", p])) for p in others]
    return c, {"project_processes_found": names, "load1": round(load1, 2), "power_line": batt.splitlines()[0] if batt else "", "top5": top5()}


def machine():
    import numpy, sentence_transformers, torch  # noqa: E401
    jv = subprocess.run([str(ROOT / "tools/jdk21/Contents/Home/bin/java"), "-version"], capture_output=True, text=True).stderr
    try:
        from importlib.metadata import version
        pyv = version("pyserini")
    except Exception:
        pyv = "unknown"
    return {"chip": sh(["sysctl", "-n", "machdep.cpu.brand_string"]),
            "performance_cores": int(sh(["sysctl", "-n", "hw.perflevel0.physicalcpu"])),
            "efficiency_cores": int(sh(["sysctl", "-n", "hw.perflevel1.physicalcpu"])),
            "ram_gb": int(sh(["sysctl", "-n", "hw.memsize"])) / 2**30,
            "macos": f'{sh(["sw_vers", "-productVersion"])} ({sh(["sw_vers", "-buildVersion"])})',
            "python": platform.python_version(), "torch": torch.__version__, "numpy": numpy.__version__,
            "sentence_transformers": sentence_transformers.__version__, "pyserini": pyv,
            "jdk": jv.splitlines()[0] if jv else "unknown", "torch_threads": torch.get_num_threads(),
            "mps_available": torch.backends.mps.is_available()}


log = {"criteria": f"criteria/stage11_criteria.md ({CRIT_SHA[:8]}...)", "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
log["machine"] = machine()
cond, state = preconditions()
log["preconditions_start"] = {"checks": cond, **state}
say("machine:", json.dumps(log["machine"]))
say("preconditions:", json.dumps(log["preconditions_start"]))
if CHECK_ONLY:
    raise SystemExit(0 if all(cond.values()) else 1)
if not all(cond.values()) and not SMOKE:
    (ROOT / "logs/stage11_cost.json").write_text(json.dumps(log, indent=1))
    raise SystemExit("preconditions not met: no timing run (criteria section 5)")

import torch  # noqa: E402
from pyserini.search.lucene import LuceneSearcher  # noqa: E402
from sentence_transformers import SentenceTransformer  # noqa: E402


# ======================================================================== helpers (Stage 7 fusion code, unchanged)
def order_desc(scores):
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


def read_run(p):
    h = {}
    for line in open(p):
        q, _, d, r, _, _ = line.split()
        h.setdefault(q, []).append((int(r), d))
    return {q: [d for _, d in sorted(v)] for q, v in h.items()}


def dir_bytes(p):
    return sum(f.stat().st_size for f in Path(p).rglob("*") if f.is_file())


def weight_bytes(name, rev):
    from huggingface_hub import try_to_load_from_cache
    for fn in ("model.safetensors", "pytorch_model.bin"):
        p = try_to_load_from_cache(name, fn, revision=rev)
        if isinstance(p, str) and os.path.exists(p):
            return {"file": fn, "bytes": os.path.getsize(p)}
    return {"file": None, "bytes": None}


# ======================================================================== retrieval functions (one query)
class Bm25:
    def __init__(self, idx):
        self.s = LuceneSearcher(str(idx))
        self.s.set_bm25(0.9, 0.4)

    def scores(self, q):
        return {h.docid: float(h.score) for h in self.s.search(q, k=100)}

    def __call__(self, q):
        return [h.docid for h in self.s.search(q, k=100)]


class DenseCPU:
    def __init__(self, D, E, I, rank_of_id):
        name, rev, self.norm = MODELS[D]
        self.m = SentenceTransformer(name, device="cpu", revision=rev)
        self.m.max_seq_length = 128
        self.E, self.I, self.rank = E, I, rank_of_id

    def scores(self, q):
        v = self.m.encode([q], batch_size=1, normalize_embeddings=self.norm, convert_to_numpy=True,
                          show_progress_bar=False)[0].astype(np.float32)
        S = self.E @ v
        cand = np.argpartition(-S, 200)[:200]
        key = np.lexsort((self.rank[cand], -S[cand]))[:100]
        return {self.I[cand[i]]: float(S[cand[i]]) for i in key}

    def __call__(self, q):
        return order_desc(self.scores(q))


class DenseMPS:
    def __init__(self, D, E, I, rank_of_id):
        name, rev, self.norm = MODELS[D]
        self.m = SentenceTransformer(name, device="mps", revision=rev)
        self.m.max_seq_length = 128
        self.Et = torch.from_numpy(E).to("mps")
        self.I, self.rank = I, rank_of_id

    def __call__(self, q):
        v = self.m.encode([q], batch_size=1, normalize_embeddings=self.norm, convert_to_tensor=True,
                          show_progress_bar=False)[0].to(torch.float32)
        vals, idx = torch.topk(self.Et @ v, 200)
        vals, idx = vals.cpu().numpy(), idx.cpu().numpy()
        key = np.lexsort((self.rank[idx], -vals))[:100]
        return order_desc({self.I[idx[i]]: float(vals[i]) for i in key})


def hybrid(kind, bm, dn, a):
    if kind == "RRF":
        return lambda q: rrf(order_desc(bm.scores(q)), order_desc(dn.scores(q)))
    return lambda q: wsf(bm.scores(q), dn.scores(q), a)


def time_system(fn, warm, sample, run_ref, keys):
    for q in warm:
        fn(q)
    lat = np.empty((REPEATS, len(sample)))
    first = []
    for r in range(REPEATS):
        for i, q in enumerate(sample):
            t = time.perf_counter_ns()
            out = fn(q)
            lat[r, i] = (time.perf_counter_ns() - t) / 1e6
            if r == 0:
                first.append(out)
    per_q = np.median(lat, axis=0)
    same = sum(1 for k, out in zip(keys, first) if run_ref.get(k[1], []) == out) if run_ref is not None else None
    return {"n_queries": len(sample), "median_ms": float(np.median(per_q)), "p95_ms": float(np.percentile(per_q, 95)),
            "mean_ms": float(per_q.mean()), "repeat_medians_ms": [float(np.median(lat[r])) for r in range(REPEATS)],
            "identical_to_run_file_share": (same / len(sample)) if same is not None else None}


# ======================================================================== queries
_, eq, _ = data.esci_small(with_docs=False)
perm = [str(x) for x in np.random.default_rng(SEED).permutation(sorted(eq, key=int))]
E_SAMPLE, WARM = perm[:N_TIMED], perm[N_TIMED:N_TIMED + N_WARM]
WARM_Q = [eq[q] for q in WARM]
_, t3q, _ = data.trec(2023, with_docs=False)
_, t4q, _ = data.trec(2024, with_docs=False)
T_KEYS = [("trec23", q) for q in sorted(t3q, key=int)] + [("trec24", q) for q in sorted(t4q, key=int)]
T_TEXT = {("trec23", q): t3q[q] for q in t3q} | {("trec24", q): t4q[q] for q in t4q}
log["queries"] = {"esci_timed": len(E_SAMPLE), "esci_warmup": len(WARM), "trec_timed": len(T_KEYS),
                  "esci_sample_sha256": hashlib.sha256(",".join(E_SAMPLE).encode()).hexdigest()}

# ======================================================================== static costs
s3 = {c: json.loads((ROOT / f"logs/stage3_build_{c}.json").read_text()) for c in ("esci", "trec")}
s7 = json.loads((ROOT / "logs/stage7_prep.json").read_text())
s6 = json.loads((ROOT / "results/stage6_cost.json").read_text())["results"]


def build_record(c, s):
    if s == "L1":
        v = s3[c].get("bm25_index_s")
        return {"s": v, "source": "Stage 3 build log" if v is not None else "not recorded (not rebuilt, criteria C8)"}
    if s == "L2":
        return {"s": s7["L2"][c]["index_s"], "source": "Stage 7 prep log"}
    r = s6[f"{c}-{s}"]
    return {"s": r["encode_s"], "source": r["build_note"]}


def matrix(c, D):
    if D == "D1":
        files = [ROOT / f"data/derived/emb/{c}.npy"]
    else:
        files = sorted((ROOT / f"data/derived/emb6/{D}/{c}").glob("chunk_[0-9]*.npy"))
    E = np.concatenate([np.load(p) for p in files]).astype(np.float32, copy=False)
    return np.ascontiguousarray(E), sum(f.stat().st_size for f in files)


RES = {"weights": {D: weight_bytes(n, r) for D, (n, r, _) in MODELS.items()}, "esci": {}, "trec": {}}

for c in ("esci", "trec"):
    say("collection", c)
    if c == "esci":
        sample, keys = [eq[q] for q in E_SAMPLE], [("esci", q) for q in E_SAMPLE]
        refs = {"L1": "runs/stage3/esci-bm25.run", "L2": "runs/stage7/esci-L2.run",
                **{D: f"runs/stage6/esci-{D}.run" for D in MODELS},
                **{f"H-{k}-{D}": f"runs/stage7/esci-H-{k}-{D}.run" for D in MODELS for k in ("RRF", "WSF")}}
        REF = {s: read_run(ROOT / p) for s, p in refs.items()}
    else:
        sample, keys = [T_TEXT[k] for k in T_KEYS], T_KEYS
        REF = {}
        for s, tmpl in (("L1", "runs/stage3/{y}-bm25.run"), ("L2", "runs/stage7/{y}-L2.run"),
                        *[(D, "runs/stage6/{y}-" + D + ".run") for D in MODELS]):
            REF[s] = {}
            for y in ("trec23", "trec24"):
                REF[s].update({f"{y}:{q}": v for q, v in read_run(ROOT / tmpl.format(y=y)).items()})
        keys = [(y, f"{y}:{q}") for y, q in T_KEYS]
    t = time.time()
    bm = {"L1": Bm25(ROOT / f"indexes/bm25-{c}"), "L2": Bm25(ROOT / f"indexes/bm25-title-{c}")}
    load = {"bm25_both_s": round(time.time() - t, 2)}
    ids = json.loads((ROOT / f"data/derived/emb/{c}.ids.json").read_text())
    rank_of_id = np.empty(len(ids), dtype=np.int64)
    rank_of_id[np.argsort(ids, kind="stable")] = np.arange(len(ids))
    Es, dn = {}, {}
    for D in (["D1"] if SMOKE else MODELS):
        t = time.time()
        Es[D], nbytes = matrix(c, D)
        assert Es[D].shape[0] == len(ids)
        dn[D] = DenseCPU(D, Es[D], ids, rank_of_id)
        load[f"{D}_cpu_s"] = round(time.time() - t, 2)
        RES[c].setdefault(D, {})["size_bytes"] = nbytes
    for s in ("L1", "L2"):
        RES[c].setdefault(s, {})["size_bytes"] = dir_bytes(ROOT / f"indexes/bm25-{c}" if s == "L1" else ROOT / f"indexes/bm25-title-{c}")
    systems = ORDER if c == "esci" else ORDER[:5]
    if SMOKE:
        systems = [s for s in systems if s in ("L1", "L2") or s.endswith("D1")]
    for s in systems:
        if s in ("L1", "L2"):
            fn = bm[s]
        elif s in MODELS:
            fn = dn[s]
        else:
            _, kind, D = s.split("-")
            fn = hybrid(kind, bm["L1"], dn[D], ALPHA[D])
            RES[c][s] = {"size_bytes": RES[c]["L1"]["size_bytes"] + RES[c][D]["size_bytes"]}
        if s in ("L1", "L2") or s in MODELS:
            RES[c][s]["build"] = build_record(c, s)
        else:
            b1, bd = build_record(c, "L1"), build_record(c, s.split("-")[2])
            RES[c][s]["build"] = {"s": (b1["s"] or 0) + bd["s"] if b1["s"] is not None else None,
                                  "source": f"L1 ({b1['source']}) + {s.split('-')[2]} ({bd['source']})"}
        RES[c][s]["latency_cpu"] = time_system(fn, WARM_Q, sample, REF.get(s), keys)
        say(c, s, "cpu", {k: RES[c][s]["latency_cpu"][k] for k in ("median_ms", "p95_ms", "identical_to_run_file_share")})
    del dn
    for D in (["D1"] if SMOKE else MODELS):
        t = time.time()
        m = DenseMPS(D, Es[D], ids, rank_of_id)
        load[f"{D}_mps_s"] = round(time.time() - t, 2)
        RES[c][D]["latency_mps"] = time_system(m, WARM_Q, sample, REF.get(D), keys)
        say(c, D, "mps", {k: RES[c][D]["latency_mps"][k] for k in ("median_ms", "p95_ms", "identical_to_run_file_share")})
        del m
        torch.mps.empty_cache()
    RES[c]["_load_s"] = load
    del Es, bm

cond_end, state_end = preconditions()
log["preconditions_end"] = {"checks": cond_end, **state_end}
log["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
out = {"written_utc": log["finished_utc"], "criteria": log["criteria"],
       "note": "Operational only. Latency is from one machine, one process, one query at a time: indicative only.",
       "machine": log["machine"], "preconditions_start": log["preconditions_start"], "preconditions_end": log["preconditions_end"],
       "queries": log["queries"], "results": RES}
if SMOKE:
    raise SystemExit(0)
J = lambda o: o.item() if hasattr(o, "item") else str(o)  # noqa: E731
(ROOT / "results/stage11_cost.json").write_text(json.dumps(out, indent=1, default=J))
log["results"] = RES
(ROOT / "logs/stage11_cost.json").write_text(json.dumps(log, indent=1, default=J))
say("done")
