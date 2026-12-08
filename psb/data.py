"""Collection loaders. Document text is fixed by criteria/stage3_criteria.md section 1: title + " " + description.

Each loader returns (docs, queries, qrels):
  docs    : list of (docid str, text str)
  queries : {qid str: query text}
  qrels   : {qid str: {docid str: grade int}}  (grade as given; ESCI labels mapped by the caller's gain scheme)
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "data" / "raw"

ESCI_GAINS = {
    "paper": {"E": 100, "S": 10, "C": 1, "I": 0},
    "code": {"E": 100, "S": 1, "C": 10, "I": 0},
}
WANDS_GRADES = {"Exact": 2, "Partial": 1, "Irrelevant": 0}


def _s(x) -> str:
    return "" if x is None or (isinstance(x, float) and x != x) else str(x)


def text_of(title, desc) -> str:
    return (_s(title) + " " + _s(desc)).strip()


def _read_queries(p):
    out = {}
    with open(p, encoding="utf-8", newline="") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if line and line != "id\tquery":
                qid, text = line.split("\t", 1)
                out[qid] = text
    return out


def _read_qrels(p):
    q = {}
    for line in open(p):
        t, _, d, g = line.split()
        q.setdefault(t, {})[d] = int(g)
    return q


def wands(with_docs=True):
    q = pd.read_csv(R / "wands/query.csv", sep="\t")
    lab = pd.read_csv(R / "wands/label.csv", sep="\t")
    queries = {str(r.query_id): r.query for r in q.itertuples()}
    qrels = {}
    for r in lab.itertuples():
        qrels.setdefault(str(r.query_id), {})[str(r.product_id)] = WANDS_GRADES[r.label]
    docs = None
    if with_docs:
        p = pd.read_csv(R / "wands/product.csv", sep="\t")
        docs = [(str(r.product_id), text_of(r.product_name, r.product_description)) for r in p.itertuples()]
    return docs, queries, qrels


def esci_small(gains="paper", with_docs=True):
    ex = pd.read_parquet(R / "esci/shopping_queries_dataset_examples.parquet",
                         columns=["query_id", "query", "product_id", "product_locale", "small_version", "split", "esci_label"])
    s = ex[(ex.product_locale == "us") & (ex.small_version == 1)]
    test = s[s.split == "test"]
    queries = {str(k): v for k, v in test.drop_duplicates("query_id")[["query_id", "query"]].itertuples(index=False)}
    g = ESCI_GAINS[gains]
    qrels = {}
    for qid, pid, lab in test[["query_id", "product_id", "esci_label"]].itertuples(index=False):
        qrels.setdefault(str(qid), {})[pid] = g[lab]
    docs = None
    if with_docs:
        ids = set(s.product_id)
        pr = pd.read_parquet(R / "esci/shopping_queries_dataset_products.parquet",
                             columns=["product_id", "product_title", "product_description", "product_locale"])
        pr = pr[(pr.product_locale == "us") & pr.product_id.isin(ids)].drop_duplicates("product_id")
        docs = [(r.product_id, text_of(r.product_title, r.product_description)) for r in pr.itertuples()]
        assert len(docs) == 482_105, len(docs)
    return docs, queries, qrels


def trec_corpus():
    docs = []
    with gzip.open(R / "trec/corpus-simple.jsonl.gz", "rt") as f:
        for line in f:
            d = json.loads(line)
            docs.append((str(d["docid"]), text_of(d["title"], d["text"])))
    return docs


def trec(year, with_docs=True):
    qf = {2023: "2023-test-queries.tsv", 2024: "2024-test-queries.tsv"}[year]
    rf = {2023: "2023-product-qrels.txt", 2024: "2024-qrels.txt"}[year]
    allq = _read_queries(R / "trec" / qf)
    qrels = _read_qrels(R / "trec" / rf)
    queries = {k: allq[k] for k in sorted(qrels, key=int)}
    return (trec_corpus() if with_docs else None), queries, qrels
