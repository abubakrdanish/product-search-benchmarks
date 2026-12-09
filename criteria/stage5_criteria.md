# Stage 5 criteria: harness gate

Written 2026-12-08, before the pyserini-simple collection was downloaded and before any Stage 5 run.
Hashed into `logs/criteria_hashes.log`. Governed by `PREREGISTRATION.md` (sha256 273da7e6…, tag `prereg-v1`).

## 1. Gate rules, copied verbatim from PREREGISTRATION.md section 7

> - **Stage 5 (harness gate).** BM25 on TREC 2023 with the organisers' pyserini-simple collection
>   (`data/pyserini-simple/collection.jsonl.gz`, title + text as indexed by the track) and Pyserini defaults.
>   - Target: `BM25-pyserini-simple-collection`, nDCG@10 0.6540.
>   - Dense target: `simple-all-MiniLM-L12-v2-zero-shot`, nDCG@10 0.5288. The brief's 0.4763 is a fine-tuned
>     checkpoint that is not public; the trec-product-search organisation on HF has no models.
>   - Tolerance: |Δ| ≤ 0.005 for BM25 and ≤ 0.02 for dense, evaluated on all 186 judged topics.
>   - **182 against 186:** if the 186-topic score misses and no documented rule produces 182 topics, the gap is
>     reported as unexplained. No 182-topic subset is chosen to fit.
>   - A miss beyond tolerance that cannot be explained stops the project at Stage 5.

Nothing below adds a threshold. Sections 2 to 5 are operational detail only.

## 2. Inputs

- **Collection:** `data/pyserini-simple/collection.jsonl.gz`, downloaded from
  `https://huggingface.co/datasets/trec-product-search/product-search-corpus/resolve/main/data/pyserini-simple/collection.jsonl.gz`.
  It must match the LFS sha256 the repository lists,
  `d7f46d94938dc880281c6206ffd350d0c1a2d3e2af7732a8f99d1d28578162b6` (573,155,645 bytes). On a mismatch: stop and
  report. The file is gitignored and is not redistributed.
- **Queries:** `data/raw/trec/2023-test-queries.tsv` (NIST), the 186 topics present in the qrels, with query text as
  given.
- **Qrels:** `data/raw/trec/2023-product-qrels.txt` (NIST). The track's HF copy `hf-2023test.qrel` holds identical
  (topic, docid, grade) triples, with tabs where NIST has spaces, so the choice between them makes no difference.
  Grades 0 to 3 are gains as given.
- **Targets:** TREC 2023 overview, arXiv:2311.07861v2, Table 3 (and Table 5): `BM25-pyserini-simple-collection`
  NDCG@10 0.6540; `simple-all-MiniLM-L12-v2-zero-shot` NDCG@10 0.5288.

## 3. Systems

- **BM25.** Pyserini 2.5.0, project JDK 21 (`tools/jdk21`).
  - Index: `python -m pyserini.index.lucene --collection JsonCollection --input data/pyserini-simple
    --index indexes/bm25-trec-pyserini-simple --generator DefaultLuceneDocumentGenerator --threads 8`.
  - Pyserini defaults otherwise: default English analyzer with Porter stemming; documents with empty `contents` are
    skipped by Pyserini, as it does by default.
  - Search: `LuceneSearcher` with its default BM25 (k1 0.9, b 0.4), top 100 per query, no RM3, no query rewriting.
- **Dense.** `sentence-transformers/all-MiniLM-L12-v2`, HF revision a50ef00143 (the D1 model).
  - **Encoding settings:** the organisers did not document them for the zero-shot baselines.
    - The 2023 overview names Tevatron only for its fine-tuning runs.
    - The track site's Tevatron example (`--q_max_len 32`, otherwise Tevatron defaults) covers a model the reader
      trains.
    - So, per the owner's instruction, the model defaults are used: mean pooling, max_seq_length 128, L2-normalised
      (cosine) as in D1.
    - Nothing is tuned to the target. No alternative setting is run for the gate.
  - **Document text:** the collection's `contents` field (the same text BM25 indexes). Documents with empty or
    whitespace-only `contents` are excluded, matching BM25's skip and Stage 3 clarification 1.
  - **Search:** exact inner product over normalised vectors, top 100, ties by docid ascending. MPS, with the same
    200-document MPS-against-CPU check as Stage 3, seed 20261208.
  - **Embedding reuse (cost only; it cannot change a score):** a Stage 3 TREC embedding (`data/derived/emb/trec.npy`,
    same model and settings) is reused for a document only if that document's `contents` string is byte-identical
    to its Stage 3 text. Every other document is encoded fresh. The script reports the counts of reused and freshly
    encoded documents.

## 4. Evaluation

- trec_eval 9.0.7 with `-c -m ndcg_cut.10`, through `psb/evalkit.py`, over all 186 judged topics. Runs are written in
  served order (score = 1000 − rank).
- The mean nDCG@10 is compared against the target to 4 decimals, and Δ = ours − target is reported unrounded.
- A 95% percentile bootstrap CI over topics is reported for context (10,000 resamples, seed 20261208). It does not
  enter the gate. The gate is |Δ| against the tolerance, as section 7 states.
- The script also reports whether every topic returned results, so that `-c` can be seen to make no difference.

## 5. Verdict and the 182 check

- **PASS:** both |Δ| are within tolerance on all 186 topics.
- **If either misses:** look for a *documented* rule that produces 182 topics.
  - "Documented" means stated in one of: the 2023 overview (arXiv:2311.07861v2), the track's web pages, NIST's
    `product2023.html` page, or the track's HF dataset cards.
  - If such a rule is found, apply it, report the score on the resulting topics, and judge the gate on it.
  - If none is found, the gap is reported as unexplained, and the score on any 182-topic subset is neither chosen
    nor used.
  - Descriptive facts about the qrels (for example judgment counts per topic) may be reported. They are not a rule.
- **STOP:** a miss beyond tolerance that this check does not explain stops the project at Stage 5.
  - No other explanation found after seeing the result lifts the stop.
  - Such a candidate is reported as a candidate only.
- **Outputs:**
  - `results/stage5_gate.json`: aggregates only, no per-topic rows.
  - `logs/stage5_*.{json,out}`.
  - Runs under `runs/stage5/` (gitignored).
