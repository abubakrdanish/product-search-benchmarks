# Stage 7 criteria: L2, α tuning, hybrids (run files only)

Written 2026-12-10, before any Stage 7 run. Hashed into `logs/criteria_hashes.log`. Governed by
`PREREGISTRATION.md` (sha256 61b546dd…: the original, Amendment 1 and Amendment 2). This file is operational
detail only. The system definitions are those of PREREGISTRATION.md section 3, reproduced in
`criteria/stage6_criteria.md` section 2, and are not restated or changed here.

## 1. What Stage 7 computes, and the one metric it is allowed

- **Run files only** (Amendment 2 standing rule). No Stage 8 work.
- **The single exception** is the α-tuning curve that section 3 requires: mean nDCG@10 under C-10, with full WANDS
  judgments, on the 120 WANDS tuning queries only, for each Dk at each α.
  - Section 3 states that this shows L1 and Dk on those 120 queries (α = 0 and α = 1).
  - No other metric is computed: no Hole@10, no metric on the WANDS test fold, ESCI or TREC, and no rerank metric.

## 2. Inputs

- **L1:** the Stage 3 Lucene indexes `indexes/bm25-{wands,esci,trec}` (title + description; k1 0.9, b 0.4).
  - L1 retrieval runs are `runs/stage3/{wands,esci,trec23,trec24}-bm25.run`.
  - Those store served-order scores, so the raw BM25 scores for WSF are recomputed by re-running the identical search.
    The script asserts that the recomputed top-100 docid order equals the Stage 3 run for every query. If any query
    differs, stop and report.
- **Dk:** the Stage 6 retrieval runs `runs/stage6/<c>-Dk.run` and embeddings: D1 `data/derived/emb/<c>.npy`, D2 and
  D3 `data/derived/emb6/<Dk>/<c>/chunk_*.npy`, rows in the order of `data/derived/emb/<c>.ids.json`.
  - Raw similarities for WSF are recomputed as query·document with the pinned model revisions on MPS: inner product
    on normalised vectors for D1 and D3, raw dot product for D2.
  - The script asserts the recomputed scores reproduce the Stage 6 order (ties by docid ascending) for every query.
    If any differs, stop and report.
- **Queries and qrels:** `psb.data` loaders, as in Stage 6.
- **WANDS tuning fold:** the 120 query ids from `default_rng(20261208).permutation` of the sorted ids, as in Stage 6.

## 3. L2: BM25 on title only

- **Index:** `indexes/bm25-title-{wands,esci,trec}`, Pyserini 2.5.0 JsonCollection, DefaultLuceneDocumentGenerator,
  8 threads, default analyzer. Project JDK 21.
- **Document set:** the same documents as L1 (non-empty title + description). The `contents` field is the title
  alone. Pyserini skips a document whose title is empty, and the number skipped is logged.
- **Search:** k1 0.9, b 0.4, top 100, `batch_search`, 8 threads.
- **Retrieval runs:** `runs/stage7/{wands,esci,trec23,trec24}-L2.run`.
- **Rerank runs:** `runs/stage7/{wands,esci}-rerank-L2.run`.
  - Each judged list is ordered by `compute_query_document_score` on the title index, ties by docid ascending.
  - A judged document missing from the title index (empty title) scores 0.
  - TREC rerank runs are not written, as in Stage 6: no section 6 test uses them, and TREC judged lists include
    products with no text.
- **L1 rerank runs** for WANDS are needed by H1 and do not exist yet. They are written in the same way on the L1
  index: `runs/stage7/{wands,esci}-rerank-L1.run`. ESCI is rewritten here with raw scores kept, and its order is
  asserted equal to `runs/stage3/esci-rerank-bm25.run`.

## 4. α tuning (section 3)

- **Grid:** α ∈ {0.0, 0.1, …, 1.0} (11 values), for D1, D2 and D3 separately.
- **WSF retrieval, per query, for one Dk:**
  - Take L1's top 100 and Dk's top 100, each with its raw scores.
  - Min-max normalise each system over its own top 100. A document absent from a system's top 100 gets 0 for that
    system.
  - Fused score = α·dense + (1 − α)·BM25 over the union. Keep the top 100, ties by docid ascending.
  - **Operational:** if a system's top-100 scores are all equal (max = min), every one of its listed documents
    normalises to 1.0.
- **Metric:** trec_eval 9.0.7 `-c -m ndcg_cut.10` through `psb/evalkit.py`, against a qrels file restricted to the
  120 tuning queries (`data/derived/qrels/wands-tuning.qrels`, grades Exact 2, Partial 1, Irrelevant 0). Mean over
  the 120 queries.
- **Choice:**
  - The α with the highest mean wins. Means are compared after rounding to 6 decimals.
  - Ties go to the α nearest 0.5.
  - **Operational:** if two tied values are equally near 0.5 (for example 0.4 and 0.6), the lower α is taken.
- **Output:** `results/stage7_alpha.json` holds the 11-point curve per Dk and the chosen α. It is hashed into
  `logs/criteria_hashes.log` before any hybrid run is built.
- The tuning runs are written to `runs/stage7/alpha/` (gitignored).

## 5. Hybrids (built after the α file is hashed)

- **H-RRF-Dk (retrieval).** Fuse L1's top 100 and Dk's top 100: score = Σ 1/(60 + rank), with ranks starting at 1.
  Keep the top 100, ties by docid ascending.
- **H-WSF-Dk (retrieval).** As in section 4, with the locked α for Dk.
- **Retrieval runs** on all four sets: `runs/stage7/{wands,esci,trec23,trec24}-H-{RRF,WSF}-Dk.run`.
  - WANDS runs cover all 480 queries. No metric is computed on them.
- **Rerank runs** (R-full and R-10 inputs), WANDS and ESCI only:
  - RRF fuses the full L1 rerank ordering and the full Dk rerank ordering of the judged list. Every judged document
    is in both, so no top-100 cut-off applies to reranking.
  - WSF min-max normalises each system's raw scores over the judged list and fuses them with the locked α.
  - Ties by docid ascending.
  - Files: `runs/stage7/{wands,esci}-rerank-H-{RRF,WSF}-Dk.run`.
- All runs are written with `psb.evalkit.write_served_run` (score = 1000 − rank).

## 6. Outputs and logs

- `results/stage7_alpha.json`: curves and the chosen α per Dk, aggregates only.
- `logs/stage7_*.{json,out}`: index sizes and build times for L2 (for Stage 11), the assertion results, and run
  counts.
- Runs, indexes and qrels stay under gitignored paths.
