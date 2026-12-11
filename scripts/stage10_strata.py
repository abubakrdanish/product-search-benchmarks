"""Stage 10: strata on ESCI-small, D1 against L1, per criteria/stage10_criteria.md (sha256 e313435b...).

Exploratory-with-prediction. Order: C8 check (stop on failure), then S10a-c raw p, Holm, descriptive strata,
sensitivity checks. Writes results/stage10_strata.json (aggregates only) and logs/stage10_strata.json.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from psb import data, evalkit as ek, stage2_rules as s2  # noqa: E402

SEED, B = 20261208, 10_000
QD = ROOT / "data/derived/qrels"
CRIT = ROOT / "criteria/stage10_criteria.md"
CRIT_SHA = "e313435bab2d34cd426a4134d1061c69071da0e24f3035b688e63ebe4329efec"
LABEL = "exploratory-with-prediction"
t0 = time.time()

assert hashlib.sha256(CRIT.read_bytes()).hexdigest() == CRIT_SHA, "criteria file changed"
assert CRIT_SHA in (ROOT / "logs/criteria_hashes.log").read_text(), "criteria hash not logged"

# ======================================================================== C8 check first
lex = s2.load()
ok, det = s2.stage2_shares_check()
print("C8 check:", ok, json.dumps(det), flush=True)
log = {"criteria": f"criteria/stage10_criteria.md ({CRIT_SHA[:8]}...)", "label": LABEL,
       "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
       "C8_check": {"passed": ok, "tolerance": 1e-6, "got_vs_stage2": det, "tables": lex}}
if not ok:
    (ROOT / "logs/stage10_strata.json").write_text(json.dumps(log, indent=1))
    raise SystemExit("C8 check FAILED: stop (criteria section 3)")

# ======================================================================== per-query values
RUNS = {("C10", "L1"): "runs/stage3/esci-bm25.run", ("C10", "D1"): "runs/stage6/esci-D1.run",
        ("R10", "L1"): "runs/stage7/esci-rerank-L1.run", ("R10", "D1"): "runs/stage6/esci-rerank-D1.run"}


def read_run(p):
    h = {}
    for line in open(p):
        q, _, d, r, _, _ = line.split()
        h.setdefault(q, []).append((int(r), d))
    return {q: [d for _, d in sorted(v)] for q, v in h.items()}


def ndcg10(qrels, run_path, qids, tag):
    pos = [q for q in qids if any(g > 0 for g in qrels.get(q, {}).values())]
    qp = QD / f"stage10-{tag}.qrels"
    ek.write_qrels({q: qrels[q] for q in pos}, qp)
    vals = ek.trec_eval_per_topic(qp, run_path, "nDCG@10", pos)
    return np.array([float(vals[q]) if q in vals else 0.0 for q in qids])


_, eq, er = data.esci_small(gains="paper", with_docs=False)
_, _, er_code = data.esci_small(gains="code", with_docs=False)
ET = sorted(eq, key=int)
assert len(ET) == 8956 and all(any(g > 0 for g in er[q].values()) for q in ET)
V = {}
for (m, s), p in RUNS.items():
    V[("paper", m, s)] = ndcg10(er, ROOT / p, ET, f"paper-{m}-{s}")
    V[("code", m, s)] = ndcg10(er_code, ROOT / p, ET, f"code-{m}-{s}")
for s in ("L1", "D1"):
    run = read_run(ROOT / RUNS[("C10", s)])
    V[("hole", s)] = np.array([sum(1 for d in run.get(q, [])[:10] if d not in er[q]) / 10 for q in ET])


def AF(g):
    A = V[(g, "C10", "L1")] - V[(g, "C10", "D1")]
    F = (V[(g, "R10", "D1")] - V[(g, "R10", "L1")]) - (V[(g, "C10", "D1")] - V[(g, "C10", "L1")])
    return A, F


A, F = AF("paper")
A_code, F_code = AF("code")

# cross-check against Stage 8's per-query values (same runs, same scorer)
try:
    import pickle
    pk = pickle.load(open(ROOT / "data/derived/stage8/per_query.pkl", "rb"))
    assert pk["ET"] == ET
    xc = {f"{m}-{s}": float(np.max(np.abs(pk["V"][("esci", m, s)] - V[("paper", m, s)]))) for m in ("R10", "C10") for s in ("L1", "D1")}
    xc["hole-L1"] = float(np.max(np.abs(pk["V"][("esci", "hole", "L1")] - V[("hole", "L1")])))
    log["stage8_crosscheck_max_abs_diff"] = xc
    print("Stage 8 cross-check:", xc, flush=True)
except FileNotFoundError:
    log["stage8_crosscheck_max_abs_diff"] = "stage 8 per-query file not present"

# ======================================================================== strata
C = [s2.classify(eq[q]) for q in ET]
band = np.array([c["band"] for c in C])
words = np.array([c["words"] for c in C])
model = np.array([c["model"] for c in C])
brand = np.array([c["brand"] for c in C])
STRATA = {
    "head": band == "head", "torso": band == "torso", "tail": band == "tail", "unseen": band == "unseen",
    "tail_or_unseen": np.isin(band, ["tail", "unseen"]),
    "words<=3": words <= 3, "words>=4": words >= 4,
    "model": model, "no_model": ~model, "brand": brand, "no_brand": ~brand,
}
sizes = {k: int(v.sum()) for k, v in STRATA.items()}
print("sizes:", sizes, flush=True)


def p2(dstar):
    return min(1.0, 2 * min((np.sum(dstar <= 0) + 1) / (B + 1), (np.sum(dstar >= 0) + 1) / (B + 1)))


def ci(x):
    return [float(np.quantile(x, 0.025)), float(np.quantile(x, 0.975))]


def unpaired(x, m1, m2):
    """Stratified unpaired bootstrap of mean(x[m1]) - mean(x[m2]); one generator, first stratum first."""
    a, b = x[m1], x[m2]
    rng = np.random.default_rng(SEED)
    d = np.empty(B)
    for i in range(B):
        ia = rng.integers(0, len(a), size=len(a))
        ib = rng.integers(0, len(b), size=len(b))
        d[i] = a[ia].mean() - b[ib].mean()
    return float(a.mean() - b.mean()), d


TESTS = [("S10a", "A", "model", "no_model"), ("S10b", "A", "brand", "no_brand"), ("S10c", "F", "tail", "head")]
T = {}
for name, qty, s1, s0 in TESTS:
    x = A if qty == "A" else F
    rec = {"label": LABEL, "statistic": f"mean {qty}({s1}) - mean {qty}({s0})", "n": [sizes[s1], sizes[s0]],
           "mean_1": float(x[STRATA[s1]].mean()), "mean_0": float(x[STRATA[s0]].mean())}
    if min(sizes[s1], sizes[s0]) < 100:
        rec["status"] = "not tested (n < 100)"
    else:
        D, d = unpaired(x, STRATA[s1], STRATA[s0])
        rec.update({"delta": D, "ci": ci(d), "p_raw": p2(d)})
    T[name] = rec
    print(name, {k: v for k, v in rec.items() if k != "label"}, flush=True)

# Holm across the tested ones (criteria C5)
tested = sorted([k for k in T if "p_raw" in T[k]], key=lambda k: T[k]["p_raw"])
m, running = len(tested), 0.0
for i, k in enumerate(tested):
    running = max(running, min(1.0, (m - i) * T[k]["p_raw"]))
    T[k]["p_holm"] = running
for k, r in T.items():
    if "p_raw" not in r:
        r["verdict"] = r["status"]
        continue
    cond = {"holm": r["p_holm"] < 0.05, "ci_excludes_0": r["ci"][0] > 0 or r["ci"][1] < 0,
            "predicted_direction": r["delta"] > 0, "material": r["delta"] >= 0.01}
    r["conditions"] = cond
    r["verdict"] = "holds" if all(cond.values()) else "does not hold"

# ======================================================================== descriptive strata
QTY = {"R10_L1": V[("paper", "R10", "L1")], "R10_D1": V[("paper", "R10", "D1")],
       "C10_L1": V[("paper", "C10", "L1")], "C10_D1": V[("paper", "C10", "D1")],
       "A": A, "F": F, "hole_L1": V[("hole", "L1")], "hole_D1": V[("hole", "D1")]}
DESC = {}
for k, msk in [("all", np.ones(len(ET), bool))] + list(STRATA.items()):
    n = int(msk.sum())
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, n, size=(B, n))
    row = {"n": n}
    for qn, x in QTY.items():
        xs = x[msk]
        row[qn] = {"mean": float(xs.mean()), "ci": ci(xs[idx].mean(1))}
    row["dR10_D1_minus_L1"] = float(QTY["R10_D1"][msk].mean() - QTY["R10_L1"][msk].mean())
    row["dC10_D1_minus_L1"] = float(QTY["C10_D1"][msk].mean() - QTY["C10_L1"][msk].mean())
    row["below_100"] = n < 100
    DESC[k] = row

# ======================================================================== sensitivity (no verdicts)
SENS = {}
D, d = unpaired(F, STRATA["tail_or_unseen"], STRATA["head"])
SENS["S10c_tail_or_unseen_vs_head"] = {"n": [sizes["tail_or_unseen"], sizes["head"]], "delta": D, "ci": ci(d), "p_raw": p2(d)}
for name, qty, s1, s0 in TESTS:
    x = A_code if qty == "A" else F_code
    D, d = unpaired(x, STRATA[s1], STRATA[s0])
    SENS[f"{name}_code_gains"] = {"n": [sizes[s1], sizes[s0]], "delta": D, "ci": ci(d), "p_raw": p2(d)}
print("sensitivity:", json.dumps(SENS), flush=True)

# ======================================================================== write
out = {"written_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
       "criteria": log["criteria"], "label": LABEL,
       "data": {"set": "ESCI-small US test", "n": len(ET), "gains": "paper (tests); code (sensitivity)",
                "pair": "D1 against L1", "hole10": "unjudged in top 10 / 10"},
       "C8_check": log["C8_check"], "stage8_crosscheck_max_abs_diff": log["stage8_crosscheck_max_abs_diff"],
       "strata_sizes": sizes, "tests": T, "holm_family": "S10a, S10b, S10c only (separate from H1-H6)",
       "descriptive": DESC, "sensitivity": SENS}
J = lambda o: o.item() if hasattr(o, "item") else str(o)  # noqa: E731
(ROOT / "results/stage10_strata.json").write_text(json.dumps(out, indent=1, default=J))
log.update({"finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seconds": round(time.time() - t0, 1),
            "strata_sizes": sizes, "tests": {k: {kk: v.get(kk) for kk in ("delta", "ci", "p_raw", "p_holm", "verdict")} for k, v in T.items()}})
(ROOT / "logs/stage10_strata.json").write_text(json.dumps(log, indent=1, default=J))
print(json.dumps(log["tests"], indent=1, default=J))
