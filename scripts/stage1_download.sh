#!/usr/bin/env bash
# Stage 1 downloads. Licences were confirmed first in docs/legal.md (2026-12-08).
# Everything lands under data/raw/ (gitignored). Never redistributed.
# Not downloaded here: AmazonQAC train (59 GB; sampled by byte range in Stage 2) and Home Depot
# (Kaggle needs a logged-in account; the owner downloads it by hand into data/raw/homedepot/).
set -euo pipefail
cd "$(dirname "$0")/.."
R=data/raw
mkdir -p $R/trec $R/esci $R/wands $R/amazonqac
get() {  # get <dest> <url>: skip if present, never overwrite
  if [ -s "$1" ]; then echo "present, skipped: $1"; return; fi
  curl -fsSL --retry 3 -o "$1.part" "$2" && mv "$1.part" "$1"
  echo "$(date -u +%FT%TZ) $(wc -c < "$1") bytes  $1  <- $2"
}
HF=https://huggingface.co/datasets

# TREC Product Search: topics and qrels from NIST, the organisers' HF copies for cross-checking, simple corpus
get $R/trec/2023-test-queries.tsv   https://trec.nist.gov/data/product/2023-test-queries.tsv
get $R/trec/2023-product-qrels.txt  https://trec.nist.gov/data/product/2023-product-qrels.txt
get $R/trec/2024-test-queries.tsv   https://trec.nist.gov/data/product/2024-test-queries.tsv
get $R/trec/2024-qrels.txt          https://trec.nist.gov/data/product/2024-qrels.txt
get $R/trec/hf-2023test.qrel        $HF/trec-product-search/product-search-2023-qrels/resolve/main/2023test.qrel
get $R/trec/hf-2023_test_queries.tsv.gz $HF/trec-product-search/product-search-2023-queries/resolve/main/2023_test_queries.tsv.gz
get $R/trec/hf-2024_test_queries.tsv $HF/trec-product-search/product-search-2024-queries/resolve/main/2024_test_queries.tsv
get $R/trec/qid2query.tsv           $HF/trec-product-search/product-search-corpus/resolve/main/data/qid2query.tsv
get $R/trec/corpus-simple.jsonl.gz  $HF/trec-product-search/product-search-corpus/resolve/main/corpus-simple.jsonl.gz
get $R/trec/trecid2asin.pickle      $HF/trec-product-search/product-search-corpus/resolve/main/trecid2asin.pickle

# ESCI (git LFS objects)
E=https://media.githubusercontent.com/media/amazon-science/esci-data/main/shopping_queries_dataset
get $R/esci/shopping_queries_dataset_examples.parquet $E/shopping_queries_dataset_examples.parquet
get $R/esci/shopping_queries_dataset_products.parquet $E/shopping_queries_dataset_products.parquet
get $R/esci/shopping_queries_dataset_sources.csv https://raw.githubusercontent.com/amazon-science/esci-data/main/shopping_queries_dataset/shopping_queries_dataset_sources.csv

# WANDS
W=https://raw.githubusercontent.com/wayfair/WANDS/main/dataset
for f in product.csv query.csv label.csv; do get $R/wands/$f $W/$f; done

# AmazonQAC: test split only
get $R/amazonqac/test.parquet $HF/amazon/AmazonQAC/resolve/main/test/part-00000-ba5fc3b2-05ee-452d-bf3d-84a2fd6a463a-c000.snappy.parquet

echo "done $(date -u +%FT%TZ)"
du -sh $R/*
