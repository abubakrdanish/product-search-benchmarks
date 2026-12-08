"""Evaluation harness: served-order run files, trec_eval per-topic metrics, exact
aggregation, stratified paired bootstrap, and the decomposition identity check.

All design points are fixed in PREREGISTRATION.md (sections 2, 4, 5 and 7).
"""
from __future__ import annotations

import json
import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
TREC_EVAL = ROOT / "tools" / "trec_eval-src" / "trec_eval"

# Anserini's flags (dl23-passage.yaml). Name -> (trec_eval measure, extra args, output measure name)
METRICS = {
    "nDCG@10": ("ndcg_cut.10", [], "ndcg_cut_10"),
    "R@100": ("recall.100", ["-l", "2"], "recall_100"),
    "R@1000": ("recall.1000", ["-l", "2"], "recall_1000"),
}

BOOT_N = 10_000
BOOT_SEED = 20261204


# ---------------------------------------------------------------- qrels
def read_qrels(path) -> dict[str, dict[str, int]]:
    q: dict[str, dict[str, int]] = {}
    with open(path) as f:
        for line in f:
            p = line.split()
            if len(p) == 4:
                q.setdefault(p[0], {})[p[2]] = int(p[3])
    return q


def restrict_qrels(qrels, keep_pid, min_grade_to_keep_topic=2):
    """Subset rule (PREREGISTRATION.md section 2): keep only judgments on passages inside the
    subset; drop topics with no passage of grade >= 2 left. Returns (restricted, dropped_topics)."""
    out, dropped = {}, []
    for t, judg in qrels.items():
        kept = {pid: g for pid, g in judg.items() if keep_pid(pid)}
        if any(g >= min_grade_to_keep_topic for g in kept.values()):
            out[t] = kept
        else:
            dropped.append(t)
    return out, sorted(dropped)


def write_qrels(qrels, path):
    with open(path, "w") as f:
        for t in sorted(qrels, key=lambda x: int(x)):
            for pid in sorted(qrels[t]):
                f.write(f"{t} 0 {pid} {qrels[t][pid]}\n")


# ---------------------------------------------------------------- runs
def write_served_run(path, hits_by_topic: dict[str, list[str]], tag: str, meta: dict):
    """Write a TREC run in SERVED order: the score column is 1000 - rank, so trec_eval
    cannot reorder anything. `meta` describes the condition and is written next to the run,
    then checked at evaluation time (guards against swapped or mislabelled run files)."""
    path = Path(path)
    with open(path, "w") as f:
        for t in sorted(hits_by_topic, key=lambda x: int(x)):
            pids = hits_by_topic[t]
            if len(set(pids)) != len(pids):
                raise ValueError(f"duplicate pid in served list for topic {t}")
            for rank, pid in enumerate(pids, start=1):
                f.write(f"{t} Q0 {pid} {rank} {1000 - rank} {tag}\n")
    Path(str(path) + ".meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True))


def read_meta(run_path) -> dict:
    return json.loads(Path(str(run_path) + ".meta.json").read_text())


# ---------------------------------------------------------------- trec_eval
def trec_eval_per_topic(qrels_path, run_path, metric: str, topics: list[str]) -> dict[str, Fraction]:
    """Per-topic values for `metric`, as exact Fractions of trec_eval's printed decimals.
    Topics in `topics` that trec_eval does not print (not retrieved) count as 0, as `-c` does.
    Cross-checks our mean against trec_eval's own 'all' line."""
    measure, extra, outname = METRICS[metric]
    cmd = [str(TREC_EVAL), "-c", "-q", "-m", measure, *extra, str(qrels_path), str(run_path)]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    per, all_val = {}, None
    for line in out.splitlines():
        name, topic, val = line.split()
        if name != outname:
            continue
        if topic == "all":
            all_val = Fraction(val)
        else:
            per[topic] = Fraction(val)
    extra_topics = set(per) - set(topics)
    if extra_topics:
        raise ValueError(f"trec_eval returned topics outside the evaluated set: {sorted(extra_topics)[:5]}")
    vals = {t: per.get(t, Fraction(0)) for t in topics}
    mean = sum(vals.values()) / len(vals)
    if all_val is None or abs(mean - all_val) > Fraction(1, 10_000):
        raise AssertionError(f"mean {float(mean):.6f} disagrees with trec_eval 'all' {all_val}")
    return vals


def mean(vals: dict[str, Fraction]) -> Fraction:
    return sum(vals.values()) / len(vals)


# ---------------------------------------------------------------- bootstrap
def _boot_means(strata: list[np.ndarray], n: int, rng) -> np.ndarray:
    """Stratified bootstrap of the pooled mean: resample within each stratum, keep stratum sizes."""
    total = sum(len(s) for s in strata)
    acc = np.zeros(n)
    for s in strata:
        idx = rng.integers(0, len(s), size=(n, len(s)))
        acc += s[idx].sum(axis=1)
    return acc / total


def paired_ci(diffs_by_stratum: dict[str, list[float]], n=BOOT_N, seed=BOOT_SEED, alpha=0.05):
    """95% percentile CI for the mean per-topic paired difference, stratified by year."""
    rng = np.random.default_rng(seed)
    strata = [np.asarray(v, dtype=float) for _, v in sorted(diffs_by_stratum.items())]
    bm = _boot_means(strata, n, rng)
    point = float(np.concatenate(strata).mean())
    lo, hi = np.quantile(bm, [alpha / 2, 1 - alpha / 2])
    return point, float(lo), float(hi)


def diff_of_deltas_ci(d_a: list[float], d_b: list[float], n=BOOT_N, seed=BOOT_SEED, alpha=0.05):
    """CI for mean(d_a) - mean(d_b) where a and b are disjoint topic sets (two years),
    each resampled independently (PREREGISTRATION.md section 7, agreement rule)."""
    rng = np.random.default_rng(seed)
    a, b = np.asarray(d_a, float), np.asarray(d_b, float)
    ma = a[rng.integers(0, len(a), size=(n, len(a)))].mean(axis=1)
    mb = b[rng.integers(0, len(b), size=(n, len(b)))].mean(axis=1)
    point = float(a.mean() - b.mean())
    lo, hi = np.quantile(ma - mb, [alpha / 2, 1 - alpha / 2])
    return point, float(lo), float(hi)


def years_disagree(d_a, d_b, threshold=0.005) -> tuple[bool, tuple]:
    point, lo, hi = diff_of_deltas_ci(d_a, d_b)
    return (abs(point) >= threshold and (lo > 0 or hi < 0)), (point, lo, hi)


# ---------------------------------------------------------------- decomposition
def check_decomposition(default_1, default_n, det_1, det_n) -> dict:
    """Assert (default@N - default@1) == (det@N - det@1) + (tiebreak@N - tiebreak@1) EXACTLY.

    tiebreak@k is computed on a separate path: per-topic differences of the matched default/det
    pair, joined by topic id. The other terms come from per-condition means. Inputs are
    {topic: Fraction}. Fails on mismatched topic sets or misaligned per-topic pairing."""
    topic_sets = [set(x) for x in (default_1, default_n, det_1, det_n)]
    if any(s != topic_sets[0] for s in topic_sets):
        raise AssertionError("decomposition: conditions evaluated on different topic sets")

    def tb_path(default, det):  # separate path: per-topic, by explicit topic join
        per = {t: default[t] - det[t] for t in sorted(default, key=int)}
        return per, sum(per.values()) / len(per)

    tb1_per, tb1 = tb_path(default_1, det_1)
    tbn_per, tbn = tb_path(default_n, det_n)
    total = mean(default_n) - mean(default_1)
    idf = mean(det_n) - mean(det_1)
    tie = tbn - tb1
    if total != idf + tie:
        raise AssertionError(f"decomposition identity failed: {total} != {idf} + {tie}")
    for t in default_1:  # per-topic form, also exact
        if (default_n[t] - default_1[t]) != (det_n[t] - det_1[t]) + (tbn_per[t] - tb1_per[t]):
            raise AssertionError(f"decomposition identity failed at topic {t}")
    return {"total": total, "idf": idf, "tiebreak": tie}


def check_meta(run_path, **expected) -> dict:
    """Assert a run file's sidecar metadata matches the condition it is being used as.
    This, not the decomposition identity, is what catches swapped or mislabelled run files:
    the identity is algebraic and holds for any four numbers."""
    meta = read_meta(run_path)
    bad = {k: (meta.get(k), v) for k, v in expected.items() if meta.get(k) != v}
    if bad:
        raise AssertionError(f"run {run_path} metadata mismatch (found, expected): {bad}")
    return meta
