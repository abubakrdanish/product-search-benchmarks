"""Stage 2 query-classification rules, copied without change from scripts/stage2_queries.py for Stage 10.

scripts/stage2_queries.py runs its whole analysis at import, so the functions it defines (norm, toks, has_brand,
is_model, band) and the constants and lookup tables they use are copied here verbatim. The table-building lines are
the Stage 2 lines, moved inside load() so nothing runs at import. criteria/stage10_criteria.md section 3 requires a
check that these copies reproduce Stage 2's ESCI-small shares before any Stage 10 metric is computed.
"""
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "data/raw"
D = ROOT / "data/derived"

# ---------------------------------------------------------------- normalisation (criteria 2)
TOK = re.compile(r"[a-z0-9]+(?:['.\-][a-z0-9]+)*")
WS = re.compile(r"\s+")


def norm(s):
    return WS.sub(" ", unicodedata.normalize("NFKC", str(s)).lower()).strip()


def toks(s):
    return TOK.findall(s)


ASIN = re.compile(r"^b0[0-9a-z]{8}$")
UNIT = re.compile(r"^\d+(\.\d+)?(x\d+(\.\d+)?)*(in|inch|inches|ft|cm|mm|m|oz|lb|lbs|gb|tb|mb|mah|w|v|hz|k|p|pc|pcs|pk|ct|qt|gal|ml|l|g|kg|mg|x)?$")

POP = BRAND_SEQS = MAXB = None


def load():
    """Builds POP (R-train popularity lookup) and the brand lexicon exactly as Stage 2 does."""
    global POP, BRAND_SEQS, MAXB
    tr = pq.read_table(D / "amazonqac_train_sample_terms.parquet").to_pandas()
    tr["term"] = tr["final_search_term"].map(norm)
    merged = tr.groupby("term").agg(n_rows=("n_rows", "sum"), pop=("pop_max", "max"))
    POP = merged["pop"].to_dict()
    DICT_LOWER = {w.strip() for w in open("/usr/share/dict/words") if w.strip() and w.strip() == w.strip().lower()}
    brands = pd.read_parquet(R / "esci/shopping_queries_dataset_products.parquet", columns=["product_brand", "product_locale"])
    bc = Counter(norm(b) for b in brands.loc[brands.product_locale == "us", "product_brand"].dropna())
    BRANDS = {b for b, c in bc.items() if c >= 20 and len(b) >= 3 and not b.replace(" ", "").isdigit() and b not in DICT_LOWER}
    BRAND_SEQS = {tuple(toks(b)) for b in BRANDS if toks(b)}
    MAXB = max(len(s) for s in BRAND_SEQS)
    return {"R-train_distinct_normalised_terms": len(merged), "brand_lexicon_entries": len(BRAND_SEQS)}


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


def band(q):
    p = POP.get(q)
    if p is None:
        return "unseen"
    return "head" if p >= 1000 else "torso" if p >= 100 else "tail"


def classify(raw_query):
    """Stage 10 strata for one raw query string (criteria section 3)."""
    q = norm(raw_query)
    ts = toks(q)
    return {"band": band(q), "words": len(ts), "model": any(is_model(t) for t in ts), "brand": has_brand(ts)}


def stage2_shares_check(tol=1e-6):
    """Reproduces Stage 2's ESCI-small shares (results/stage2_queries.json). Returns (ok, details)."""
    ex = pd.read_parquet(R / "esci/shopping_queries_dataset_examples.parquet",
                         columns=["query_id", "query", "product_locale", "small_version"])
    us = ex[ex.product_locale == "us"]
    qs = [norm(s) for s in us[us.small_version == 1].drop_duplicates("query_id")["query"].tolist()]
    ref = json.loads((ROOT / "results/stage2_queries.json").read_text())["results"]["ESCI-small"]
    F = []
    for q in qs:
        ts = toks(q)
        b = band(q)
        F.append({"brand": has_brand(ts), "model": any(is_model(t) for t in ts), "head": b == "head",
                  "torso": b == "torso", "tail": b == "tail", "unseen": b == "unseen",
                  "tail_or_unseen": b in ("tail", "unseen"), "words": len(ts)})
    det = {"n": [len(qs), ref["n"]]}
    ok = len(qs) == ref["n"]
    for k in ("brand", "model", "head", "torso", "tail", "unseen", "tail_or_unseen"):
        got = sum(f[k] for f in F) / len(F)
        det[k] = [round(got, 6), round(ref[k]["share"], 6)]
        ok &= abs(got - ref[k]["share"]) < tol
    wm = sum(f["words"] for f in F) / len(F)
    det["words_mean"] = [round(wm, 6), round(ref["words"]["mean"], 6)]
    ok &= abs(wm - ref["words"]["mean"]) < tol
    return bool(ok), det
