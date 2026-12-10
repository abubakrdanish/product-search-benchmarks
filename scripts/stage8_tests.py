"""Stage 8: the 11 confirmatory tests, per criteria/stage8_criteria.md v2 (sha256 7f871e77...).

Raw p-values for all 11 first, then Holm. Writes results/stage8_tests.json (aggregates only) and logs/stage8_tests.json.
Per-query values stay in data/derived/stage8/ (gitignored).
"""
import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
from scipy.stats import kendalltau, rankdata

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from psb import data, evalkit as ek  # noqa: E402

SEED, B, NPERM = 20261208, 10_000, 100_000
QD = ROOT / "data/derived/qrels"
LOC = ROOT / "data/derived/stage8"
LOC.mkdir(parents=True, exist_ok=True)
SYS = ["L1", "L2", "D1", "D2", "D3", "H-RRF-D1", "H-RRF-D2", "H-RRF-D3", "H-WSF-D1", "H-WSF-D2", "H-WSF-D3"]
t_start = time.time()


def c10_path(c, s):
    if s == "L1":
        return ROOT / f"runs/stage3/{c}-bm25.run"
    if s in ("D1", "D2", "D3"):
        return ROOT / f"runs/stage6/{c}-{s}.run"
    return ROOT / f"runs/stage7/{c}-{s}.run"


def r10_path(c, s):
    if s in ("L1", "L2"):
        return ROOT / f"runs/stage7/{c}-rerank-{s}.run"
    if s in ("D1", "D2", "D3"):
        return ROOT / f"runs/stage6/{c}-rerank-{s}.run"
    return ROOT / f"runs/stage7/{c}-rerank-{s}.run"


def read_run(p):
    h = {}
    for line in open(p):
        q, _, d, r, _, _ = line.split()
        h.setdefault(q, []).append((int(r), d))
    return {q: [d for _, d in sorted(v)] for q, v in h.items()}


def ndcg10(qrels, run_path, qids, tag):
    """Per-query nDCG@10 (array in qids order). Topics with no gain>0 judgment score 0 (criteria C9);
    trec_eval is given only topics with a positive judgment, so its 'all' cross-check stays valid."""
    pos = [q for q in qids if any(g > 0 for g in qrels.get(q, {}).values())]
    qp = QD / f"stage8-{tag}.qrels"
    ek.write_qrels({q: qrels[q] for q in pos}, qp)
    vals = ek.trec_eval_per_topic(qp, run_path, "nDCG@10", pos)
    return np.array([float(vals[q]) if q in vals else 0.0 for q in qids])


def hole10(qrels, run, qids):
    return np.array([sum(1 for d in run.get(q, [])[:10] if d not in qrels.get(q, {})) / 10 for q in qids])


def p2(dstar):
    """Two-sided bootstrap p (criteria A7)."""
    return min(1.0, 2 * min((np.sum(dstar <= 0) + 1) / (B + 1), (np.sum(dstar >= 0) + 1) / (B + 1)))


def ci(x):
    return [float(np.quantile(x, 0.025)), float(np.quantile(x, 0.975))]


def flip(A_R, B_R, A_C, B_C):
    """Criteria A10 / C2: joint bootstrap; p_flip = 1 if same sign, else max(p_R, p_C)."""
    dR, dC = A_R - B_R, A_C - B_C
    idx = np.random.default_rng(SEED).integers(0, len(dR), size=(B, len(dR)))
    sR, sC = dR[idx].mean(1), dC[idx].mean(1)
    mR, mC = float(dR.mean()), float(dC.mean())
    pR, pC = p2(sR), p2(sC)
    opposite = (mR > 0 and mC < 0) or (mR < 0 and mC > 0)
    ciR, ciC = ci(sR), ci(sC)
    excl = (ciR[0] > 0 or ciR[1] < 0) and (ciC[0] > 0 or ciC[1] < 0)
    mat = abs(mR) >= 0.01 and abs(mC) >= 0.01
    return {"delta_R10": mR, "ci_R10": ciR, "p_R10": pR, "delta_C10": mC, "ci_C10": ciC, "p_C10": pC,
            "opposite_signs": opposite, "both_ci_exclude_0": excl, "both_material": mat,
            "p_raw": max(pR, pC) if opposite else 1.0}


# ======================================================================== data
_, wq, wr = data.wands(with_docs=False)
wids = sorted(wq, key=int)
fold = set(str(x) for x in np.random.default_rng(SEED).permutation(wids)[:120])
wtest_all = [q for q in wids if q not in fold]
wexcl = [q for q in wtest_all if not any(g > 0 for g in wr[q].values())]
WT = [q for q in wtest_all if q not in wexcl]
_, eq, er = data.esci_small(gains="paper", with_docs=False)
_, _, er_code = data.esci_small(gains="code", with_docs=False)
ET = [q for q in sorted(eq, key=int) if any(g > 0 for g in er[q].values())]
_, t3q, t3r = data.trec(2023, with_docs=False)
_, t4q, t4r = data.trec(2024, with_docs=False)
T3, T4 = sorted(t3q, key=int), sorted(t4q, key=int)
log = {"criteria": "criteria/stage8_criteria.md v2 (7f871e77...)", "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
       "n": {"WANDS-test": len(WT), "WANDS-test_excluded_no_positive": wexcl, "ESCI": len(ET), "TREC23": len(T3), "TREC24": len(T4)}}
print(log["n"], flush=True)

# ---------------- sparsified WANDS judgments (C8, C9)
rng = np.random.default_rng(SEED)
s_rand = {}
for q in WT:  # ascending integer id, excluded query skipped
    docs = sorted(wr[q])
    keep = docs if len(docs) < 16 else list(rng.choice(docs, size=16, replace=False))
    s_rand[q] = {d: wr[q][d] for d in keep}
l1w = read_run(c10_path("wands", "L1"))
s_pool1 = {q: {d: wr[q][d] for d in l1w.get(q, [])[:16] if d in wr[q]} for q in WT}
log["sparsify"] = {
    "S-rand_queries_kept_all_lt16": sum(1 for q in WT if len(wr[q]) < 16),
    "S-rand_queries_no_positive": sum(1 for q in WT if not any(g > 0 for g in s_rand[q].values())),
    "S-pool1_queries_no_positive": sum(1 for q in WT if not any(g > 0 for g in s_pool1[q].values())),
    "S-pool1_mean_judgments_kept": float(np.mean([len(s_pool1[q]) for q in WT])),
}
print(log["sparsify"], flush=True)

# ---------------- per-query matrices
V = {}  # V[(collection, definition/judgments, system)] = per-query array
for s in SYS:
    V[("wands", "R10", s)] = ndcg10(wr, r10_path("wands", s), WT, f"wands-full-R10-{s}")
    V[("wands", "C10", s)] = ndcg10(wr, c10_path("wands", s), WT, f"wands-full-C10-{s}")
    V[("wands", "C10-Srand", s)] = ndcg10(s_rand, c10_path("wands", s), WT, f"wands-srand-C10-{s}")
    V[("wands", "C10-Spool1", s)] = ndcg10(s_pool1, c10_path("wands", s), WT, f"wands-spool1-C10-{s}")
    V[("wands", "hole", s)] = hole10(wr, read_run(c10_path("wands", s)), WT)
    V[("esci", "R10", s)] = ndcg10(er, r10_path("esci", s), ET, f"esci-paper-R10-{s}")
    V[("esci", "C10", s)] = ndcg10(er, c10_path("esci", s), ET, f"esci-paper-C10-{s}")
    V[("esci", "R10-code", s)] = ndcg10(er_code, r10_path("esci", s), ET, f"esci-code-R10-{s}")
    V[("esci", "C10-code", s)] = ndcg10(er_code, c10_path("esci", s), ET, f"esci-code-C10-{s}")
    V[("esci", "hole", s)] = hole10(er, read_run(c10_path("esci", s)), ET)
    print("scored", s, flush=True)
for D in ("D1", "D2", "D3"):
    V[("trec23", "hole", D)] = hole10(t3r, read_run(c10_path("trec23", D)), T3)
    V[("trec24", "hole", D)] = hole10(t4r, read_run(c10_path("trec24", D)), T4)
pickle.dump({"V": V, "WT": WT, "ET": ET}, open(LOC / "per_query.pkl", "wb"))

# ======================================================================== the 11 tests: raw p first
T = {}
T["H1"] = {"pair": "D1 - L1", "set": f"WANDS-test ({len(WT)})",
           **flip(V[("wands", "R10", "D1")], V[("wands", "R10", "L1")], V[("wands", "C10", "D1")], V[("wands", "C10", "L1")])}
for h, s in (("H2a", "D2"), ("H2b", "D3"), ("H3a", "H-RRF-D1"), ("H3b", "H-WSF-D1")):
    T[h] = {"pair": f"{s} - L1", "set": f"ESCI ({len(ET)}), paper gains",
            **flip(V[("esci", "R10", s)], V[("esci", "R10", "L1")], V[("esci", "C10", s)], V[("esci", "C10", "L1")])}

# H4
mean = {k: float(v.mean()) for k, v in V.items()}
E = np.array([mean[("esci", "hole", s)] - mean[("esci", "hole", "L1")] for s in SYS])
M = np.array([mean[("esci", "C10", s)] / mean[("esci", "C10", "L1")] - mean[("esci", "R10", s)] / mean[("esci", "R10", "L1")]
              for s in SYS])
rE, rM = rankdata(E), rankdata(M)


def spearman(a, b):
    return float(np.corrcoef(a, b)[0, 1])


rho = spearman(rE, rM)
prng = np.random.default_rng(SEED)
perm = np.argsort(prng.random((NPERM, len(SYS))), axis=1)
rMc = rM - rM.mean()
rEc = rE - rE.mean()
rhos = (rMc[perm] @ rEc) / (np.sqrt((rMc ** 2).sum() * (rEc ** 2).sum()))
T["H4"] = {"systems": SYS, "E": E.tolist(), "M": M.tolist(), "rho": rho, "threshold": -0.6,
           "p_raw": float((np.sum(np.abs(rhos) >= abs(rho) - 1e-12) + 1) / (NPERM + 1)), "n_perm": NPERM}

# H5a (unpaired, C5)
h23, h24 = V[("trec23", "hole", "D2")], V[("trec24", "hole", "D2")]
r5 = np.random.default_rng(SEED)
d5 = np.empty(B)
for b in range(B):
    i3 = r5.integers(0, len(h23), size=len(h23))
    i4 = r5.integers(0, len(h24), size=len(h24))
    d5[b] = h23[i3].mean() - h24[i4].mean()
D5 = float(h23.mean() - h24.mean())
T["H5a"] = {"label": "direction seen before testing", "system": "D2", "hole23": float(h23.mean()), "hole24": float(h24.mean()),
            "delta": D5, "ci": ci(d5), "p_raw": p2(d5)}
# H5b (paired)
d = V[("trec23", "hole", "D3")] - V[("trec23", "hole", "D1")]
idx = np.random.default_rng(SEED).integers(0, len(d), size=(B, len(d)))
sb = d[idx].mean(1)
T["H5b"] = {"label": "direction seen before testing", "pair": "D3 - D1, TREC23", "delta": float(d.mean()), "ci": ci(sb),
            "p_raw": p2(sb)}

# H6a, H6b (v2: bias-corrected tau)
idx = np.random.default_rng(SEED).integers(0, len(WT), size=(B, len(WT)))
FULL = np.stack([V[("wands", "C10", s)] for s in SYS], 1)
for h, key, side in (("H6a", "C10-Srand", "ge"), ("H6b", "C10-Spool1", "lt")):
    S = np.stack([V[("wands", key, s)] for s in SYS], 1)
    tau_hat = float(kendalltau(FULL.mean(0), S.mean(0)).statistic)
    taus = np.array([kendalltau(FULL[i].mean(0), S[i].mean(0)).statistic for i in idx])
    shift = tau_hat - float(np.nanmean(taus))
    tc = taus + shift
    p = (np.sum(tc < 0.8) + 1) / (B + 1) if side == "ge" else (np.sum(tc >= 0.8) + 1) / (B + 1)
    T[h] = {"judgments": key.split("-")[1], "tau_hat": tau_hat, "ci_uncorrected": ci(taus), "bias_shift": shift,
            "threshold": 0.8, "prediction": "tau >= 0.8" if side == "ge" else "tau < 0.8", "p_raw": float(p),
            "means_full": dict(zip(SYS, FULL.mean(0).tolist())), "means_sparse": dict(zip(SYS, S.mean(0).tolist())),
            "nan_draws": int(np.isnan(taus).sum())}

# H6c
P1 = np.stack([V[("wands", "C10-Spool1", s)] for s in SYS], 1)
fm, pm = FULL[idx].mean(1), P1[idx].mean(1)          # B x 11
rel_star = (pm - fm) / fm
rel_hat = (P1.mean(0) - FULL.mean(0)) / FULL.mean(0)
iL1 = SYS.index("L1")
h6c, desc = {}, {}
for s in SYS[1:]:
    i = SYS.index(s)
    ds = rel_star[:, i] - rel_star[:, iL1]
    rec = {"delta": float(rel_hat[i] - rel_hat[iL1]), "ci": ci(ds), "p": p2(ds),
           "abs_loss_diff": float((FULL.mean(0)[i] - P1.mean(0)[i]) - (FULL.mean(0)[iL1] - P1.mean(0)[iL1]))}
    (h6c if s in ("D1", "D2", "D3") else desc)[s] = rec
T["H6c"] = {"rel_change": dict(zip(SYS, rel_hat.tolist())), "per_Dk": h6c, "p_raw": max(v["p"] for v in h6c.values()),
            "descriptive_outside_family": desc}

# ======================================================================== Holm (after all raw p)
order = ["H1", "H2a", "H2b", "H3a", "H3b", "H4", "H5a", "H5b", "H6a", "H6b", "H6c"]
raw = {h: T[h]["p_raw"] for h in order}
srt = sorted(order, key=lambda h: raw[h])
adj, run_max = {}, 0.0
for j, h in enumerate(srt):
    run_max = max(run_max, min(1.0, (len(order) - j) * raw[h]))
    adj[h] = run_max
for h in order:
    T[h]["p_holm"] = adj[h]
    T[h]["passes_holm"] = adj[h] <= 0.05


def ci_excl(c):
    return c[0] > 0 or c[1] < 0


for h in ("H1", "H3a", "H3b"):
    det = T[h]["opposite_signs"] and T[h]["both_ci_exclude_0"] and T[h]["both_material"] and T[h]["passes_holm"]
    T[h]["verdict"] = "flip detected (prediction fails)" if det else "flip not detected"
for h in ("H2a", "H2b"):
    det = T[h]["opposite_signs"] and T[h]["both_ci_exclude_0"] and T[h]["both_material"] and T[h]["passes_holm"]
    T[h]["verdict"] = "holds (flip detected)" if det else "does not hold (flip not detected)"
T["H4"]["verdict"] = "holds" if (T["H4"]["passes_holm"] and T["H4"]["rho"] <= -0.6) else "does not hold"
for h in ("H5a", "H5b"):
    ok = T[h]["passes_holm"] and ci_excl(T[h]["ci"]) and T[h]["delta"] >= 0.02
    T[h]["verdict"] = ("holds" if ok else "does not hold") + " (direction seen before testing)"
T["H6a"]["verdict"] = "holds" if (T["H6a"]["passes_holm"] and T["H6a"]["tau_hat"] >= 0.8) else "does not hold"
T["H6b"]["verdict"] = "holds" if (T["H6b"]["passes_holm"] and T["H6b"]["tau_hat"] < 0.8) else "does not hold"
ok6c = all(v["delta"] < 0 and ci_excl(v["ci"]) and v["delta"] <= -0.01 for v in h6c.values())
T["H6c"]["verdict"] = "holds" if (ok6c and T["H6c"]["passes_holm"]) else "does not hold"

# ======================================================================== descriptive summary (aggregates)
summary = {}
for c, n in (("esci", len(ET)), ("wands", len(WT))):
    summary[c] = {"n": n, "systems": {s: {"R10": mean[(c, "R10", s)], "C10": mean[(c, "C10", s)],
                                          "hole@10_C10": mean[(c, "hole", s)]} for s in SYS}}
sens = {}
for s in ["D1", "D2", "D3", "H-RRF-D1", "H-WSF-D1"]:
    sens[s] = {"delta_R10_code": float((V[("esci", "R10-code", s)] - V[("esci", "R10-code", "L1")]).mean()),
               "delta_C10_code": float((V[("esci", "C10-code", s)] - V[("esci", "C10-code", "L1")]).mean())}
out = {"written_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
       "criteria": "criteria/stage8_criteria.md v2, sha256 7f871e77e545c81b5bafeb3902328ceb0aa6fd21b9d2117c47d6fc4674f2ba87",
       "n": log["n"], "sparsify": log["sparsify"], "tests": T, "holm_order": srt,
       "summary_ndcg10": summary, "sensitivity_esci_code_gains_outside_family": sens}
(ROOT / "results/stage8_tests.json").write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
log["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
log["seconds"] = round(time.time() - t_start, 1)
(ROOT / "logs/stage8_tests.json").write_text(json.dumps(log, indent=1))
for h in order:
    print(h, round(T[h]["p_raw"], 5), round(T[h]["p_holm"], 5), T[h]["verdict"], flush=True)
