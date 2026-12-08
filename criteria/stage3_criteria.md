# Stage 3 criteria: holes and task definitions

written_utc: 2026-12-08T07:04:00Z, before any index is built or any run exists.

Known before writing:
- Stage 1 counts.
- Stage 2 results.
- The owner's restructure: WANDS is primary, raw ESCI is the sparse regime, TREC 2023 is a case study, TREC 2024 is a
  secondary check (80 topics; synthetic queries).
- The published BM25 figures for ESCI listed in docs/writeup-notes.md.

Stage 3 is descriptive and has no gate. Rules are fixed here. Any later change is labelled POST-HOC.

## 1. Collections

| Collection | Corpus | Queries | Judgments |
|---|---|---|---|
| WANDS | 42,994 products, `product.csv` | all 480 | `label.csv` (Exact, Partial, Irrelevant) |
| ESCI-small | the 482,105 US products of the small version (Task 1), text from `shopping_queries_dataset_products.parquet` | US small-version **test** queries (8,956) | every small-version US row for that query (181,701 rows) |
| TREC23 | `corpus-simple.jsonl.gz`, 1,118,658 products | the 186 judged | `2023-product-qrels.txt` |
| TREC24 | the same corpus | the 80 judged | `2024-qrels.txt` (grade −1 counts as judged) |

- **Document text, identical for every collection and both systems:** title + " " + description. Missing values
  become "". This means `product_name` + `product_description` for WANDS, `product_title` + `product_description`
  for ESCI, and `title` + `text` for TREC.
- **Query text:** the raw string.

## 2. Systems

- **BM25.** Pyserini 2.5.0 (Lucene), default English analyser (Porter stemmer, Lucene stopwords), k1 = 0.9,
  b = 0.4. One index per collection over the document text above. Top 100 retrieved. (The pyserini-simple JSON
  layout is reproduced separately in Stage 5 if needed for the published number.)
- **Dense.** `sentence-transformers/all-MiniLM-L12-v2`, off-the-shelf, not fine-tuned. The model's default maximum
  sequence length (inputs truncated). L2-normalised embeddings. Exact (brute-force) cosine search. Top 100.
  - Ties are broken by docid ascending.
  - Encoding runs on MPS. Retrieval sets are checked against a CPU re-encode of 200 random documents per collection:
    the top-10 must agree for 95% or more of queries on those documents' scores (|cosine difference| < 1e-4), or the
    run is redone on CPU.

## 3. Hole@10

- For each query: the share of the top 10 retrieved products with **no** judgment for that query, at any grade
  (including 0 and −1). Hole@10 is the mean over queries.
- Also reported:
  - Judged@10 = 1 − Hole@10 (the brief's "share of each system's top 10 carrying any judgment");
  - the distribution of per-query hole counts (0 to 10);
  - Hole@10 for dense minus BM25, as a paired per-query difference.
- 95% percentile bootstrap CIs over queries: 10,000 resamples, seed 20261208.
- **BEIR's 6.4%** is quoted only after it has been checked in the BEIR paper. Until then it is not cited.

## 4. Task definitions and random floors (ESCI-small test queries)

| Id | Definition | Metric |
|---|---|---|
| R-full | rerank each query's judged list (the Task 1 candidates) | nDCG over the full list |
| R-10 | the same | nDCG@10 |
| C-10 | retrieve from the 482,105-product catalogue; unjudged products count as gain 0 | nDCG@10 |

- **Gains**, as integers for trec_eval (nDCG is invariant to scaling a linear gain):
  - **paper gains:** E 100, S 10, C 1, I 0 (= 1 / 0.1 / 0.01 / 0);
  - **released-code gains** (S and C swapped): E 100, S 1, C 10, I 0.
  - Both are reported for every definition.
- **Random-ordering floor.** The exact expectation, not a simulation. For a query with n candidates whose gains sum
  to G:

  E[DCG@k] = (G / n) · Σ_{j=1}^{min(k,n)} 1 / log2(j+1)

  E[nDCG@k] = E[DCG@k] / IDCG@k, because IDCG is fixed per query. The floor is the mean over queries.
  - For C-10, n = 482,105 (a uniformly random top 10 from the catalogue).
  - Queries whose IDCG is 0 (no product with a positive gain) are excluded from every definition and counted.
- **Our systems under each definition.**
  - BM25 rerank: Pyserini `compute_query_document_score` for each judged product, sorted descending, ties broken by
    product id ascending.
  - Dense rerank: cosine over the judged products.
  - C-10: the Hole@10 runs.
  - All scores go through trec_eval 9.0.7 `ndcg` (full list) and `ndcg_cut.10`, with `-c`, through `psb/evalkit.py`.
- **Placing the published figures.** Each value in the notes table is assigned to R-full, R-10 or C-10 by its own
  stated protocol. Where the protocol differs from ours (title-only text, a 1,000-query sample, Terrier rather than
  Lucene, a different gain scheme), the difference is listed beside it. No published figure is called reproduced in
  Stage 3. Reproduction is Stage 5's job, and only for TREC.

## 5. Outputs

- `results/stage3_holes.json` and `results/stage3_task_definitions.json`: aggregates and per-query metric values,
  keyed by official query id, with no text.
- Run files go under `runs/` (gitignored).

## Clarification 1 (pre-result for TREC), 2026-12-08T07:24:30Z

Pyserini does not index documents with empty text. TREC has 38,487 products whose title and text are both empty
(1,080,171 of 1,118,658 remain). WANDS and ESCI-small have none: their indexes hold every product. Rule: documents
with empty text are excluded from BOTH systems, so the two systems search the same corpus. A dense model would map
them all to one identical vector. Their judgments stay in the qrels. TREC 2023 judged 4,715 of them (grade 0: 4,705,
grade 1: 9, grade 2: 1); TREC 2024 judged none. Those products can never be retrieved, and this is reported. No TREC
run existed when this was written. The WANDS and ESCI runs are unaffected.
