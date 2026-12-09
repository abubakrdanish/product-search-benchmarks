# Stage 6 criteria: dense runs D1–D3 (no scoring)

Written 2026-12-09, before any Stage 6 encoding. Hashed into `logs/criteria_hashes.log`. Governed by
`PREREGISTRATION.md` (sha256 cd6c9790…, which is the original 273da7e6… plus Amendment 1). Everything below the
verbatim block is operational detail. No threshold is added.

## 1. Ordering rule (owner, 2026-12-09)

PREREGISTRATION.md section 3 says α is chosen before any test-fold or ESCI hybrid result. Therefore in Stage 6:
- **No nDCG** (or any other effectiveness metric) is computed on any collection or definition. trec_eval is not
  called.
- **No metric of any kind** is computed on the WANDS test fold (360 queries).
- **Produced:** run files only, plus Hole@10 (with a 95% CI) for D1–D3 on ESCI-small test (8,956), TREC 2023 (186),
  TREC 2024 (80) and the WANDS tuning fold (120).
- **Not done:** no hybrid is built, α is not tuned, and no hypothesis is tested. No difference between systems or
  years is computed, even though the Hole@10 values bear on H5a and H5b. Those tests belong to Stage 8.

## 2. System definitions, copied verbatim from PREREGISTRATION.md sections 3 and 4

> ## 3. Systems (built in Stages 5 to 7; fixed now)
> 
> **Document text:** title + " " + description, as in Stage 3. Empty-text documents are excluded. All runs return the
> top 100.
> 
> | Id | System |
> |---|---|
> | L1 | BM25, Pyserini 2.5.0, k1 0.9, b 0.4, title + description (Stage 3 system) |
> | L2 | BM25 as L1 but title only (a lexical variant) |
> | D1 | all-MiniLM-L12-v2 (HF sha a50ef00143), cosine (normalised) |
> | D2 | msmarco-distilbert-base-tas-b (sha b12d9352e7), dot product (not normalised, as the model was trained) |
> | D3 | multi-qa-MiniLM-L6-cos-v1 (sha b207367332), cosine; **in neither TREC pool** |
> | H-RRF-Dk | reciprocal rank fusion of L1 and Dk (k = 1, 2, 3); RRF constant 60, top 100 of each, no tuning |
> | H-WSF-Dk | weighted score fusion of L1 and Dk: per-query min-max normalisation over each system's top 100 (absent = 0), score = α·dense + (1 − α)·BM25 |
> 
> - **Dense details.** Every dense model runs with max_seq_length 128. This is the default for D1 and D3. **For D2 it
>   is a deviation from its default of 512, for comparability and cost.** Exact search; ties broken by docid ascending.
> - **α tuning.** α ∈ {0.0, 0.1, …, 1.0}, chosen per dense model on the WANDS tuning fold by mean nDCG@10 under C-10
>   with full WANDS judgments.
>   - Ties go to the α nearest 0.5.
>   - One α per model, applied unchanged to every collection and definition.
>   - α is chosen before any test-fold or ESCI hybrid result is computed. Tuning does show L1 and Dk on the 120
>     tuning queries (α = 0 and α = 1), and this is stated.
> - **11 systems in all:** L1, L2, D1–D3, three RRF, three WSF.
> - **Not Gemini.** The catalogue cannot go through a rate-limited API. The deviation from the owner's production
>   embedding model is a limitation, recorded in the README.
> 

> ## 4. Definitions, gains and metrics
> 
> - **R-full:** rerank each query's judged list; nDCG over the full list.
> - **R-10:** the same; nDCG@10.
> - **C-10:** retrieve from the collection's catalogue; nDCG@10; unjudged = gain 0.
> - **Rerank for each system:**
>   - L1 and L2 use Pyserini `compute_query_document_score` on their own index.
>   - Dk uses its similarity.
>   - Hybrids fuse the two orderings (RRF) or the min-max-normalised scores over the judged list (WSF).
>   - Ties are broken by docid ascending.
> - **Gains:**
>   - WANDS: Exact 2, Partial 1, Irrelevant 0.
>   - ESCI: paper gains E 100 / S 10 / C 1 / I 0 (primary); released-code gains (S ↔ C) as a sensitivity check.
>   - TREC: grades 0–3. Grade −1 (2024) has gain 0 and counts as judged.
> - trec_eval 9.0.7 with `-c`, through `psb/evalkit.py`.
> - **Hole@10** is reported beside every C-10 result.
> 

Stage 6 builds D1, D2 and D3 only. L1 runs exist from Stage 3 (`runs/stage3/`). L2 and the hybrids are not built
here.

## 3. Models (HF revisions, verified on load)

| Id | Model | Full revision | Similarity | Normalised |
|---|---|---|---|---|
| D1 | sentence-transformers/all-MiniLM-L12-v2 | a50ef00143b4d5391434df20ae11632588ac25be | cosine | yes |
| D2 | sentence-transformers/msmarco-distilbert-base-tas-b | b12d9352e776979147078a8975a4885042984fd1 | dot product | **no** |
| D3 | sentence-transformers/multi-qa-MiniLM-L6-cos-v1 | b207367332321f8e44f96e224ef15bc607f4dbf0 | cosine | yes |

- Each model is loaded with `revision=<full sha>`. The script asserts that the snapshot directory name equals that
  sha.
- `max_seq_length` is set to 128 for all three and asserted after loading. Pooling is each model's own
  sentence-transformers configuration (logged).
- Queries and documents are encoded the same way within each model.

## 4. Documents and queries

- Document text: `psb.data` loaders (title + " " + description), with empty-text documents excluded (Stage 3
  clarification 1):
  - WANDS: 42,994 documents.
  - ESCI-small (US, small version): 482,105.
  - TREC: 1,080,171, from `corpus-simple.jsonl.gz`. One TREC corpus serves both years.
- Queries:
  - WANDS: all 480. The runs cover all 480; metrics are computed on the tuning 120 only.
  - ESCI-small test: 8,956.
  - TREC 2023: 186 judged.
  - TREC 2024: 80 judged.
- WANDS tuning fold: `numpy.random.default_rng(20261208).permutation` of the WANDS query ids sorted as integers; the
  first 120 are tuning.

## 5. D1 reuse of the Stage 3 embeddings

Stage 3 embeddings (`data/derived/emb/{wands,esci,trec}.npy`) are reused for D1 only if every condition holds:
- **(a) Model revision.** The Stage 3 model files are the a50ef00143 snapshot. It is the only snapshot in the HF
  cache, first downloaded during the Stage 3 build.
- **(b) Settings.** max_seq_length 128 (from the Stage 3 logs) and normalised (from the Stage 3 code).
- **(c) Text.** Stage 3 ids equal the Stage 6 document ids in the same order, and the Stage 3 code used the same
  loaders, with empty-text documents excluded.
- **(d) Empirical check.**
  - Draw 500 documents per collection (seed 20261208) and re-encode them on CPU with the pinned revision.
  - Every stored vector must match within 1e-4 (max absolute difference). Every stored vector norm must be within
    1e-3 of 1.

If any check fails, D1 is re-encoded for that collection, and the reason is logged.

## 6. Encoding

- **Device and priority:** MPS (fallback CPU), process run under `nice -n 10`, batch size 256.
- **Chunking:**
  - Documents are encoded in chunks of 20,000, in loader order.
  - Each chunk is saved as `data/derived/emb6/<D>/<collection>/chunk_<i>.npy` (float32): written to a temporary
    file, then renamed.
  - Its wall-clock encode time goes in a sidecar `chunk_<i>.json`.
  - On restart, existing chunks are skipped, so a crash or sleep resumes at the first missing chunk.
- **Order:** WANDS, then ESCI, then TREC. Within each collection D2, then D3 (D1 is reused or re-encoded first if
  needed).
- **Estimates:** before each encode the script prints an estimated time and the total remaining. They are based on
  the Stage 3 D1 times (WANDS 80 s, ESCI 842 s, TREC 2,503 s), scaled by 2.0 for D2 and 0.5 for D3, then rescaled by
  the measured rate once chunks finish.
- An MPS-against-CPU check, as in Stage 3, is run on 200 documents and all queries per model and collection, and
  logged.

## 7. Retrieval runs (C-10 inputs)

- Exact search: the full score matrix over all documents, computed in query batches of 256. Score is inner product
  (D1, D3 on normalised vectors = cosine; D2 raw dot product).
- Top 100 per query. Ties are broken by docid ascending, as a string comparison, as in Stage 3.
- Runs are written with `psb.evalkit.write_served_run` (score = 1000 − rank) to
  `runs/stage6/<collection>-<D>.run`, with collection ∈ {wands, esci, trec23, trec24}.

## 8. Rerank runs (R-full and R-10 inputs)

- One rerank run per system serves both R-full and R-10, since they share the ordering. Each query's judged list is
  ordered by the system's similarity, ties by docid ascending.
- Written for **WANDS (all 480 queries) and ESCI-small test**: `runs/stage6/<collection>-rerank-<D>.run`.
  - These are the collections where section 6 uses R-definitions (H1 on WANDS; H2 and H4 on ESCI).
  - Every judged WANDS and ESCI product has text and an embedding.
- TREC rerank runs are not written. No section 6 test uses them, and TREC judged lists include products with no text
  or absent from the corpus, which would need a rule the pre-registration does not give.

## 9. Hole@10 (the only metric in Stage 6)

- Hole@10 = the share of a query's top 10 with no judgment at any grade (TREC 2024 grade −1 counts as judged), as in
  Stage 3. It is computed on the C-10 runs only.
- CI: 95% percentile bootstrap over queries, 10,000 resamples, seed 20261208, per system and collection, unpaired.
  No differences are computed.
- Sets: ESCI-small test (8,956), TREC 2023 (186), TREC 2024 (80), WANDS tuning fold (120).
- D1 on ESCI, TREC 2023 and TREC 2024 is also compared against the Stage 3 values (67.2/70.9 is L1/D1 ESCI; D1
  TREC 4.6% and 13.1%), as a reuse consistency check.

## 10. Cost record (for Stage 11)

- Per system and collection: encode wall time (sum of chunk times), documents, vector dimension, matrix bytes on disk
  (the "index"), and query encode plus search time.
- The times are under `nice -n 10`, on a machine not held quiet, and are labelled so. They are not Stage 11 latency.

## 11. Outputs

- `results/stage6_holes.json`: Hole@10 aggregates and CIs only, no per-query rows.
- `results/stage6_cost.json`.
- `logs/stage6_*.{json,out}`.
- Runs and embeddings stay under `runs/` and `data/` (gitignored).
