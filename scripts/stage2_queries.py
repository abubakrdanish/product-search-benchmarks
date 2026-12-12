"""Stage 2: are the benchmark queries representative of real demand?

Implements criteria/stage2_criteria.md (sha256 logged in logs/criteria_hashes.log) exactly.
Writes results/stage2_queries.json (aggregates only). The misspelling measure was discarded (amendment 2).
"""
import json
import re
import sys
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "data/raw"
D = ROOT / "data/derived"
SEED = 20261208
BOOT = 10_000

# ---------------------------------------------------------------- normalisation (criteria 2)
TOK = re.compile(r"[a-z0-9]+(?:['.\-][a-z0-9]+)*")
WS = re.compile(r"\s+")


def norm(s):
    return WS.sub(" ", unicodedata.normalize("NFKC", str(s)).lower()).strip()


def toks(s):
    return TOK.findall(s)


# ---------------------------------------------------------------- load query sets (criteria 1)
def read_queries(p):
    out = {}
    with open(p, encoding="utf-8", newline="") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if not line or line == "id\tquery":
                continue
            qid, text = line.split("\t", 1)
            out[qid] = text
    return out


def qrel_topics(p):
    return {line.split()[0] for line in open(p)}


q23, q24 = read_queries(R / "trec/2023-test-queries.tsv"), read_queries(R / "trec/2024-test-queries.tsv")
j23, j24 = qrel_topics(R / "trec/2023-product-qrels.txt"), qrel_topics(R / "trec/2024-qrels.txt")
ex = pd.read_parquet(R / "esci/shopping_queries_dataset_examples.parquet",
                     columns=["query_id", "query", "product_locale", "small_version"])
us = ex[ex.product_locale == "us"]
esci_large = us.drop_duplicates("query_id")[["query_id", "query"]]
esci_small = us[us.small_version == 1].drop_duplicates("query_id")[["query_id", "query"]]
src = pd.read_csv(R / "esci/shopping_queries_dataset_sources.csv")
wq = pd.read_csv(R / "wands/query.csv", sep="\t")
ASIN = re.compile(r"^b0[0-9a-z]{8}$")

SETS = {
    "TREC23-judged": [q23[k] for k in sorted(j23)],
    "TREC23-all": list(q23.values()),
    "TREC24-judged": [q24[k] for k in sorted(j24)],
    "TREC24-all": list(q24.values()),
    "ESCI-small": esci_small["query"].tolist(),
    "ESCI-large": esci_large["query"].tolist(),
    "WANDS": wq["query"].tolist(),
}
PRIMARY = ["TREC23-judged", "TREC24-judged", "ESCI-small", "WANDS"]
HOMEDEPOT = "--homedepot" in sys.argv  # criteria section 1: same frozen rules, separate output, no gate role
if HOMEDEPOT:
    import zipfile
    _z = zipfile.ZipFile(R / "homedepot/train.csv.zip")
    _hd = pd.read_csv(_z.open("train.csv"), encoding="latin-1")
    SETS = {"HomeDepot": sorted(set(_hd["search_term"].astype(str)))}
    PRIMARY = []
SETS = {k: [norm(s) for s in v] for k, v in SETS.items()}
EXTRA = {}
if not HOMEDEPOT:
    EXTRA = {"TREC23-all-noASIN": [s for s in SETS["TREC23-all"] if not ASIN.match(s)]}
    es = esci_small.merge(src, on="query_id", how="left")
    for source, g in es.groupby("source"):
        EXTRA[f"ESCI-small:{source}"] = [norm(s) for s in g["query"]]

# ---------------------------------------------------------------- reference (criteria 2)
r_test = [norm(s) for s in pq.read_table(R / "amazonqac/test.parquet", columns=["final_search_term"]).column(0).to_pylist()]
tr = pq.read_table(D / "amazonqac_train_sample_terms.parquet").to_pandas()
tr["term"] = tr["final_search_term"].map(norm)
merged = tr.groupby("term").agg(n_rows=("n_rows", "sum"), pop=("pop_max", "max"))
train_meta = json.loads((D / "amazonqac_train_sample_meta.json").read_text())
POP = merged["pop"].to_dict()
NROWS = merged["n_rows"].to_dict()
FREQ = Counter()
for term, n in NROWS.items():
    for t in toks(term):
        FREQ[t] += n
print(f"R-train sample: {train_meta['rows']} searches, {len(merged)} distinct normalised terms, "
      f"{len(FREQ)} distinct tokens", flush=True)

# ---------------------------------------------------------------- lexicons (criteria 3)
DICT_LOWER = {w.strip() for w in open("/usr/share/dict/words") if w.strip() and w.strip() == w.strip().lower()}
brands = pd.read_parquet(R / "esci/shopping_queries_dataset_products.parquet", columns=["product_brand", "product_locale"])
bc = Counter(norm(b) for b in brands.loc[brands.product_locale == "us", "product_brand"].dropna())
BRANDS = {b for b, c in bc.items() if c >= 20 and len(b) >= 3 and not b.replace(" ", "").isdigit() and b not in DICT_LOWER}
BRAND_SEQS = {tuple(toks(b)) for b in BRANDS if toks(b)}
BRAND_TOKENS = {t for s in BRAND_SEQS for t in s}
MAXB = max(len(s) for s in BRAND_SEQS)
print(f"brand lexicon: {len(BRAND_SEQS)} entries", flush=True)

UNIT = re.compile(r"^\d+(\.\d+)?(x\d+(\.\d+)?)*(in|inch|inches|ft|cm|mm|m|oz|lb|lbs|gb|tb|mb|mah|w|v|hz|k|p|pc|pcs|pk|ct|qt|gal|ml|l|g|kg|mg|x)?$")
COLOUR = set("black white red blue green yellow pink purple orange brown grey gray silver gold beige navy teal ivory "
             "cream tan maroon burgundy turquoise khaki charcoal clear transparent multicolor multicolored rose bronze "
             "copper olive mint lavender coral aqua".split())
SIZE_TOK = set("xs s m l xl xxl xxxl 2xl 3xl small medium large king queen twin full mini petite plus".split())
DIM_UNITS = "in|inch|inches|ft|feet|foot|cm|mm|m|meter|yard|yd|oz|lb|lbs|qt|gal|gallon|ml|l|liter|litre|g|kg|quart"
SIZE_FUSED = re.compile(rf"^\d+(\.\d+)?({DIM_UNITS})$")
DIM_SET = set(DIM_UNITS.split("|"))
NUM = re.compile(r"^\d+(\.\d+)?$")
BYX = re.compile(r"\d+(\.\d+)?x\d+")
MATERIAL = set("cotton leather wood wooden metal steel stainless glass plastic silk wool linen bamboo ceramic aluminum "
               "aluminium polyester velvet marble oak walnut rubber silicone nylon denim cashmere brass iron canvas "
               "suede fabric porcelain acrylic resin vinyl teak pine granite concrete wicker rattan jute foam microfiber".split())
QWORDS = "pack|pk|count|ct|pcs|pc|pieces|piece|set|pairs|pair|rolls|roll|sheets|bags|packs"
Q_FUSED = re.compile(rf"^\d+({QWORDS})$")
QSET = set(QWORDS.split("|"))
MULT = re.compile(r"^\d+x$")


def has_brand(ts):
    for n in range(1, min(MAXB, len(ts)) + 1):
        for i in range(len(ts) - n + 1):
            if tuple(ts[i:i + n]) in BRAND_SEQS:
                return True
    return False


def is_model(t):
    if ASIN.match(t):
        return True
    if t.isdigit():  # amendment 1 (pre-result): the unit exclusion applies only to tokens with a letter
        return len(t) >= 5
    if UNIT.match(t):
        return False
    letters, digits = any(c.isalpha() for c in t), any(c.isdigit() for c in t)
    return (len(t) >= 4 and letters and digits) or (t.isdigit() and len(t) >= 5)


def has_size(ts):
    for i, t in enumerate(ts):
        if t in SIZE_TOK or SIZE_FUSED.match(t) or BYX.search(t):
            return True
        if NUM.match(t) and i + 1 < len(ts) and ts[i + 1] in DIM_SET:
            return True
    return False


def has_quantity(ts):
    for i, t in enumerate(ts):
        if Q_FUSED.match(t):
            return True
        if NUM.match(t) and i + 1 < len(ts) and ts[i + 1] in QSET:
            return True
        if t in ("pack", "set", "box", "case") and i + 2 < len(ts) and ts[i + 1] == "of" and NUM.match(ts[i + 2]):
            return True
    return bool(ts) and (MULT.match(ts[0]) or MULT.match(ts[-1])) is not None


AZ = "abcdefghijklmnopqrstuvwxyz"
_miss_cache = {}


def edits1(w):
    splits = [(w[:i], w[i:]) for i in range(len(w) + 1)]
    out = set()
    for a, b in splits:
        if b:
            out.add(a + b[1:])
        if len(b) > 1:
            out.add(a + b[1] + b[0] + b[2:])
        for c in AZ:
            if b:
                out.add(a + c + b[1:])
            out.add(a + c + b)
    out.discard(w)
    return out


def misspelt_token(t):
    """Returns the correcting candidate, or None (criteria 3.5)."""
    if t in _miss_cache:
        return _miss_cache[t]
    res = None
    if t.isalpha() and len(t) >= 4 and t not in DICT_LOWER and t not in BRAND_TOKENS and FREQ.get(t, 0) < 1000:
        need = 100 * max(1, FREQ.get(t, 0))
        best = max(((FREQ.get(c, 0), c) for c in edits1(t)), default=(0, None))
        if best[0] >= need:
            res = best[1]
    _miss_cache[t] = res
    return res


def band(q):
    p = POP.get(q)
    if p is None:
        return "unseen"
    return "head" if p >= 1000 else "torso" if p >= 100 else "tail"


def features(q):
    ts = toks(q)
    col = any(t in COLOUR for t in ts)
    siz = has_size(ts)
    mat = any(t in MATERIAL for t in ts)
    qty = has_quantity(ts)
    b = band(q)
    return {
        "words": len(ts), "chars": len(q),
        "brand": has_brand(ts), "model": any(is_model(t) for t in ts), "asin": any(ASIN.match(t) for t in ts),
        "colour": col, "size": siz, "material": mat, "quantity": qty, "any_attribute": col or siz or mat or qty,
        "band": b, "head": b == "head", "torso": b == "torso", "tail": b == "tail", "unseen": b == "unseen",
        "tail_or_unseen": b in ("tail", "unseen"), "exact_overlap": b != "unseen",
        "_tokens": ts,
    }


WORD_BINS = [str(i) for i in range(0, 16)] + ["16+"]
CHAR_BINS = [f"{5 * i}-{5 * i + 4}" for i in range(20)] + ["100+"]


def hist(vals, kind):
    h = Counter()
    for v in vals:
        if kind == "words":
            h["16+" if v >= 16 else str(v)] += 1
        else:
            h["100+" if v >= 100 else f"{5 * (v // 5)}-{5 * (v // 5) + 4}"] += 1
    bins = WORD_BINS if kind == "words" else CHAR_BINS
    return np.array([h[b] for b in bins], dtype=float)


def tvd(a, b):
    return 0.5 * np.abs(a / a.sum() - b / b.sum()).sum()


BIN_DIMS = ["brand", "model", "asin", "colour", "size", "material", "quantity", "any_attribute",
            "head", "torso", "tail", "unseen", "tail_or_unseen", "exact_overlap"]
HEADLINE = ["words", "chars", "brand", "model", "any_attribute", "head", "exact_overlap"]  # amendment 2: misspelt discarded


def share_ci(x, y):
    rng = np.random.default_rng(SEED)
    nx, ny, px, py = len(x), len(y), float(np.mean(x)), float(np.mean(y))
    d = rng.binomial(nx, px, BOOT) / nx - rng.binomial(ny, py, BOOT) / ny
    lo, hi = np.quantile(d, [0.025, 0.975])
    return px, px - py, float(lo), float(hi)


def tvd_ci(hx, hy):
    rng = np.random.default_rng(SEED)
    bx = rng.multinomial(int(hx.sum()), hx / hx.sum(), BOOT)
    by = rng.multinomial(int(hy.sum()), hy / hy.sum(), BOOT)
    t = 0.5 * np.abs(bx / bx.sum(1, keepdims=True) - by / by.sum(1, keepdims=True)).sum(1)
    lo, hi = np.quantile(t, [0.025, 0.975])
    return tvd(hx, hy), float(lo), float(hi)


def quantiles(v):
    return {f"p{p}": float(np.percentile(v, p)) for p in (10, 25, 50, 75, 90)}


def describe(name, queries, ref=None):
    F = [features(q) for q in queries]
    out = {"n": len(queries)}
    for k in ("words", "chars"):
        v = [f[k] for f in F]
        out[k] = {"hist_bins": WORD_BINS if k == "words" else CHAR_BINS, "hist": hist(v, k).astype(int).tolist(),
                  "mean": float(np.mean(v)), **quantiles(v)}
    for k in BIN_DIMS:
        out[k] = {"share": float(np.mean([f[k] for f in F]))}
    occ = Counter(t for f in F for t in f["_tokens"])
    tot = sum(occ.values())
    out["token_coverage"] = sum(c for t, c in occ.items() if FREQ.get(t, 0) > 0) / tot if tot else None
    if ref is not None:
        Fr = ref["_F"]
        mat = {}
        for k in ("words", "chars"):
            hx, hy = hist([f[k] for f in F], k), hist([f[k] for f in Fr], k)
            t, lo, hi = tvd_ci(hx, hy)
            out[k].update({"tvd_vs_ref": t, "tvd_ci": [lo, hi]})
            mat[k] = bool(t >= 0.10 and lo >= 0.05)
        for k in BIN_DIMS:
            p, d, lo, hi = share_ci([f[k] for f in F], [f[k] for f in Fr])
            out[k].update({"diff_vs_ref": d, "diff_ci": [lo, hi]})
            if k in HEADLINE:
                mat[k] = bool(abs(d) >= 0.05 and (lo > 0 or hi < 0))
        out["materially_different"] = mat
        out["n_material"] = int(sum(mat.values()))
    out["_F"] = F
    return out


def demand_coverage(queries, r_occ, n=480, draws=1000):
    rng = np.random.default_rng(SEED)
    tot = sum(r_occ.values())
    if len(queries) <= n:
        V = {t for q in queries for t in toks(q)}
        return {"mean": sum(c for t, c in r_occ.items() if t in V) / tot, "draws": 1, "flag": f"set has {len(queries)} < {n} queries: used whole"}
    qt = [set(toks(q)) for q in queries]
    vals = []
    for _ in range(draws):
        idx = rng.choice(len(queries), size=n, replace=False)
        V = set().union(*(qt[i] for i in idx))
        vals.append(sum(c for t, c in r_occ.items() if t in V) / tot)
    return {"mean": float(np.mean(vals)), "p2.5": float(np.quantile(vals, 0.025)), "p97.5": float(np.quantile(vals, 0.975)), "draws": draws}


ref = describe("R-test", r_test)
r_occ = Counter(t for f in ref["_F"] for t in f["_tokens"])
results = {"R-test": ref}
for name, qs in {**SETS, **EXTRA}.items():
    results[name] = describe(name, qs, ref)
    results[name]["demand_coverage_480"] = demand_coverage(qs, r_occ)
    print(f"{name:<34} n={len(qs):>6}  material={results[name].get('n_material')}", flush=True)
results["R-test"]["demand_coverage_480"] = demand_coverage(r_test, r_occ)

# R-train row sample as a cross-check set (criteria 6). Clarification: estimated on 200,000 searches drawn
# (with replacement, probability proportional to searches) from the sample, and R-unique on 200,000 distinct
# terms drawn uniformly; computing features for every distinct term is not needed for a point estimate.
rng_x = np.random.default_rng(SEED)
if HOMEDEPOT:
    out = {"written_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "criteria": "criteria/stage2_criteria.md",
           "note": "Home Depot train search terms (unique). Local side check only: excluded from the project because the data-use rules could not be confirmed (docs/legal.md).",
           "results": {k: {kk: vv for kk, vv in v.items() if kk != "_F"} for k, v in results.items()}}
    (ROOT / "results/stage2_homedepot.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v.get("n_material") for k, v in out["results"].items()}))
    raise SystemExit(0)
terms = np.array(list(NROWS))
w = np.array(list(NROWS.values()), dtype=float)
rows_draw = terms[rng_x.choice(len(terms), size=200_000, replace=True, p=w / w.sum())].tolist()
uniq_draw = terms[rng_x.choice(len(terms), size=200_000, replace=False)].tolist()
for label, qs in (("R-train-rows (search-weighted, 200k draw)", rows_draw), ("R-unique (distinct terms, 200k draw)", uniq_draw)):
    results[label] = describe(label, qs, ref)
    print(f"{label:<34} material={results[label]['n_material']}", flush=True)

# gate (criteria 5)
gate = {s: {"n_material": results[s]["n_material"], "close": results[s]["n_material"] <= 2,
            "material_dims": [k for k, v in results[s]["materially_different"].items() if v]} for s in PRIMARY}
gate_sets = ["TREC23-judged", "TREC24-judged", "ESCI-small"]
gate["verdict"] = ("NARROW: all of TREC23, TREC24, ESCI-small are CLOSE" if all(gate[s]["close"] for s in gate_sets)
                   else "PROCEED: at least one gate set is not CLOSE")

# misspelling measure discarded (criteria amendment 2, post-hoc); misspelt_token() kept only as the record of what was tried

for v in results.values():
    v.pop("_F", None)
out = {
    "written_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "criteria": "criteria/stage2_criteria.md",
    "reference": {"R-test_rows": len(r_test), "R-train_sample": {k: v for k, v in train_meta.items() if k != "row_groups_picked"},
                  "R-train_distinct_normalised_terms": len(merged), "brand_lexicon_entries": len(BRAND_SEQS)},
    "clarifications": ["word-length histogram has a '0' bin for queries with no [a-z0-9] token (rule listed 1..16+)",
                       "terms that collide after normalisation are merged: searches summed, popularity = max",
                       "R-train cross-check and R-unique estimated on 200,000-term seeded draws (see code comment)",
                       "amendment 2 (POST-HOC): misspelling measure discarded as unreliable; headline list is 7 dimensions"],
    "results": results, "gate": gate,
}
(ROOT / "results/stage2_queries.json").write_text(json.dumps(out, indent=1))
print(json.dumps(gate, indent=1))
