# Pre-registration: can you trust product search benchmarks?

Written 2026-12-08, after Stages 1 to 3 (descriptive) and before any confirmatory result. Its SHA-256 is recorded in
`logs/criteria_hashes.log` when it is written. Any later change is an amendment, appended to this file with a timestamp
and labelled pre-result or POST-HOC.

Standing rule for every output: nothing here reconstructs or describes Amazon's search system. AmazonQAC, ESCI and
the TREC collections are used as published data. ESCI's candidates came from "a commercial product search engine"
(ESCI paper), and nothing in this project characterises that engine.

## 1. What is already known (Stages 1 to 3), stated so that nothing below predicts it

Details and sources are in `docs/writeup-notes.md`, `results/stage1_counts.json`, `results/stage2_queries.json`,
`results/stage3_holes.json` and `results/stage3_task_definitions.json`.

1. **Data.**
   - The TREC corpus has 1,118,658 US products; 38,487 have empty text and are excluded from every system.
   - Both TREC years have LLM-generated queries.
   - 2023: 186 judged topics (the paper evaluates 182; unexplained); 2024: 80.
   - ESCI is Apache-2.0. Home Depot's licence text is not yet quoted.
   - The track's documents disagree on its task structure (CatA/CatB) and corpus size (see the notes' "Documentation
     discrepancy").
2. **Queries (Stage 2).**
   - In form, the benchmarks other than TREC 2023 are broadly similar to real demand (AmazonQAC, the only real-demand
     reference).
   - Benchmarks count each query once. That gives the popular head 2.3 to 6.2 times less weight than traffic does
     (head share 15.6% of searches against 2.5 to 6.7%).
   - Relative to a uniform draw of distinct real terms (0.2% head), the benchmarks hold more head queries, not fewer.
   - TREC 2023 differs on 7 of 7 dimensions. ESCI-small and TREC24 are longer (median 4 words against 3).
   - The misspelling measure was discarded as unreliable.
3. **Hole@10 (Stage 3)**, BM25 against off-the-shelf all-MiniLM-L12-v2:

   | Collection | BM25 | MiniLM-L12 |
   |---|---|---|
   | WANDS | 19.3% | 17.2% (even-handed but about 20% unjudged) |
   | ESCI-small (catalogue) | 67.2% | 70.9% |
   | TREC23 (MiniLM pooled) | 0.4% | 4.6% |
   | TREC24 (MiniLM not pooled) | 0.0% | 13.1% |

4. **ESCI task definitions (Stage 3), on the 8,956 US small-version test queries.**
   - The random-ordering floor is 0.747 (rerank the judged list, full nDCG) and 0.578 (@10). It is below 0.0001 for
     catalogue retrieval.
   - BM25: R-full 0.820, R-10 0.695, C-10 0.296.
   - MiniLM-L12: 0.829, 0.711, 0.271.
   - **The flip is already observed:** dense is above BM25 on both rerank definitions, and BM25 is above dense on
     catalogue retrieval, with non-overlapping CIs. **It is not predicted below.** Only its generalisation is.
5. **WANDS:** only Hole@10 has been computed. No WANDS nDCG has been computed for any system or definition. The
   BM25 and MiniLM-L12 WANDS run files exist.

## 2. Collections and roles (owner's restructure, 2026-12-08)

| Collection | Role | Queries used for confirmatory tests |
|---|---|---|
| **WANDS** | primary, well-judged and even-handed | 360 test queries, after a seeded 25% tuning fold (120) is held out |
| **ESCI-small** | the sparsely judged regime (median 16 judged per query) | 8,956 US small-version test queries; catalogue 482,105 |
| **TREC 2023** | a case study of two failure modes at once: LLM-generated queries and a narrow pool (4 groups, mostly the organisers' baselines) | 186 judged |
| **TREC 2024** | a secondary check; **80 topics, LLM-generated queries**, stated wherever it appears | 80 judged |
| Home Depot | query characterisation only (Stage 2) | none |

- **Tuning fold:** `numpy.random.default_rng(20261208).permutation` of the sorted WANDS query ids; the first 120 are
  tuning and the rest test.
- **TREC 2023 and 2024 are never pooled or averaged.** They differ in query generation, pools and judging depth. Each
  is reported separately with its own n.

## 3. Systems (built in Stages 5 to 7; fixed now)

**Document text:** title + " " + description, as in Stage 3. Empty-text documents are excluded. All runs return the
top 100.

| Id | System |
|---|---|
| L1 | BM25, Pyserini 2.5.0, k1 0.9, b 0.4, title + description (Stage 3 system) |
| L2 | BM25 as L1 but title only (a lexical variant) |
| D1 | all-MiniLM-L12-v2 (HF sha a50ef00143), cosine (normalised) |
| D2 | msmarco-distilbert-base-tas-b (sha b12d9352e7), dot product (not normalised, as the model was trained) |
| D3 | multi-qa-MiniLM-L6-cos-v1 (sha b207367332), cosine; **in neither TREC pool** |
| H-RRF-Dk | reciprocal rank fusion of L1 and Dk (k = 1, 2, 3); RRF constant 60, top 100 of each, no tuning |
| H-WSF-Dk | weighted score fusion of L1 and Dk: per-query min-max normalisation over each system's top 100 (absent = 0), score = α·dense + (1 − α)·BM25 |

- **Dense details.** Every dense model runs with max_seq_length 128. This is the default for D1 and D3. **For D2 it
  is a deviation from its default of 512, for comparability and cost.** Exact search; ties broken by docid ascending.
- **α tuning.** α ∈ {0.0, 0.1, …, 1.0}, chosen per dense model on the WANDS tuning fold by mean nDCG@10 under C-10
  with full WANDS judgments.
  - Ties go to the α nearest 0.5.
  - One α per model, applied unchanged to every collection and definition.
  - α is chosen before any test-fold or ESCI hybrid result is computed. Tuning does show L1 and Dk on the 120
    tuning queries (α = 0 and α = 1), and this is stated.
- **11 systems in all:** L1, L2, D1–D3, three RRF, three WSF.
- **Not Gemini.** The catalogue cannot go through a rate-limited API. The deviation from the owner's production
  embedding model is a limitation, recorded in the README.

## 4. Definitions, gains and metrics

- **R-full:** rerank each query's judged list; nDCG over the full list.
- **R-10:** the same; nDCG@10.
- **C-10:** retrieve from the collection's catalogue; nDCG@10; unjudged = gain 0.
- **Rerank for each system:**
  - L1 and L2 use Pyserini `compute_query_document_score` on their own index.
  - Dk uses its similarity.
  - Hybrids fuse the two orderings (RRF) or the min-max-normalised scores over the judged list (WSF).
  - Ties are broken by docid ascending.
- **Gains:**
  - WANDS: Exact 2, Partial 1, Irrelevant 0.
  - ESCI: paper gains E 100 / S 10 / C 1 / I 0 (primary); released-code gains (S ↔ C) as a sensitivity check.
  - TREC: grades 0–3. Grade −1 (2024) has gain 0 and counts as judged.
- trec_eval 9.0.7 with `-c`, through `psb/evalkit.py`.
- **Hole@10** is reported beside every C-10 result.

## 5. Statistics

- **Materiality:** 0.01 nDCG (absolute) for score differences; 2 pp for Hole@10 differences.
- **CIs:** 95% percentile bootstrap over queries; 10,000 resamples; seed 20261208.
  - Paired where the queries are shared.
  - Unpaired between TREC years.
  - Bootstrap p-values (two-sided) from the same resamples.
- **Multiple comparisons:** Holm–Bonferroni at familywise α = 0.05 across the confirmatory family H1–H6 below
  (11 tests: H1, H2a, H2b, H3a, H3b, H4, H5a, H5b, H6a, H6b, H6c; H6c is one test that holds only if all three Dk
  lose more than L1).
  - A test "holds" only if it passes after Holm AND its effect meets the materiality threshold.
  - Unadjusted CIs are also reported.
- **Predictions of "no flip"** (H1, H3a, H3b) can only be reported as "flip not detected", with both differences and
  their CIs. Absence is never claimed: the Holm-adjusted test is of the flip criterion, and failing it is not proof of
  no flip.
- **"Flip" for a pair (A, B) between definitions X and Y:** the paired difference A − B has opposite signs under X
  and Y, AND both CIs exclude 0, AND both |differences| ≥ 0.01.
- **TREC 2023 power.** With 186 topics (182 in the paper), intervals will be wide. A null on TREC is reported as
  "not detected at n = 186", never as "no effect".

## 6. Confirmatory hypotheses and predictions (made before L2, D2, D3 and every hybrid exist)

| | Question (not yet known) | Prediction | Test |
|---|---|---|---|
| H1 | Does the ESCI flip (D1 vs L1, R-10 against C-10) also occur on WANDS? | **No flip on WANDS.** WANDS holes are even-handed, so catalogue retrieval should not penalise dense. | flip rule, WANDS test fold |
| H2a, H2b | Does the ESCI flip hold for the other dense models (D2 vs L1, D3 vs L1)? | **Yes for both.** | flip rule, ESCI |
| H3a, H3b | Does the flip hold for hybrids (H-RRF-D1 vs L1, H-WSF-D1 vs L1) on ESCI? | **No flip for either.** The hybrid is above L1 under R-10 and not materially below it under C-10, because fusion keeps BM25's top hits, which are the judged ones. | flip rule, ESCI |
| H4 | Does the size of each system's move between definitions track its Hole@10, across the 11 systems on ESCI? Move M_s = (C-10_s / C-10_L1) − (R-10_s / R-10_L1); hole excess E_s = Hole@10_s − Hole@10_L1 (C-10). | **Spearman ρ(E, M) ≤ −0.6:** the more a system's results go unjudged, the more it loses on catalogue retrieval relative to reranking. | permutation test, 100,000 permutations, seed 20261208 |
| H5a | Pooling crossover: is D2 (TAS-B, pooled in 2024 only) the mirror of D1 (MiniLM, pooled in 2023 only)? | **D2 Hole@10 is higher in 2023 than in 2024** (unpaired difference, CI excludes 0, ≥ 2 pp). | TREC23 against TREC24 |
| H5b | Does a model in neither pool (D3) show more holes than the pooled MiniLM in 2023? | **D3 Hole@10 on TREC23 exceeds D1's** (paired on 186 topics, ≥ 2 pp). | TREC23 |
| H6a, H6b, H6c | **"The same systems, scored twice"**, within one collection: WANDS test queries, C-10, scored against full judgments and against two sparsified judgment sets. S-rand keeps 16 randomly chosen judged products per query (seed 20261208), which is sparsity alone. S-pool1 keeps only judgments on L1's top 16, which is sparsity plus a single-system lexical pool. This is a simulation of a one-system pool, not a model of any company's engine. | **H6a:** the ranking of the 11 systems is preserved under S-rand (Kendall τ with full ≥ 0.8). **H6b:** it is not preserved under S-pool1 (τ < 0.8). **H6c:** under S-pool1, dense and hybrid systems lose more than L1 (each Dk's relative score change is below L1's; the brief's original prediction). | τ with bootstrap CI; paired differences |

Deliberately not predicted, because they have already been observed: the ESCI flip for D1 against L1, the MiniLM
holes in 2023 and 2024, and the ESCI floors.

## 7. Stage plan from here

- **Stage 5 (harness gate).** BM25 on TREC 2023 with the organisers' pyserini-simple collection
  (`data/pyserini-simple/collection.jsonl.gz`, title + text as indexed by the track) and Pyserini defaults.
  - Target: `BM25-pyserini-simple-collection`, nDCG@10 0.6540.
  - Dense target: `simple-all-MiniLM-L12-v2-zero-shot`, nDCG@10 0.5288. The brief's 0.4763 is a fine-tuned
    checkpoint that is not public; the trec-product-search organisation on HF has no models.
  - Tolerance: |Δ| ≤ 0.005 for BM25 and ≤ 0.02 for dense, evaluated on all 186 judged topics.
  - **182 against 186:** if the 186-topic score misses and no documented rule produces 182 topics, the gap is
    reported as unexplained. No 182-topic subset is chosen to fit.
  - A miss beyond tolerance that cannot be explained stops the project at Stage 5.
- **Stage 6:** D1–D3 on all collections, with Hole@10 beside every result.
- **Stage 7:** α tuning on the WANDS fold, then the hybrids.
- **Stage 8:** H1–H4 and H6.
- **Stage 9 (does it travel?):** H1 against the ESCI flip.
  - Agreement means the ESCI pattern (whether dense ranks above or below BM25 under each definition) also appears on
    WANDS. Disagreement is reported as a result.
  - The prediction above (no flip on WANDS) **is a prediction of disagreement**, attributed to judgment density.
- **Stage 10:** ESCI-small, C-10 against R-10, for D1 against L1, by query property: head, torso and tail (Stage 2
  lookup), word length (≤ 3 against ≥ 4), model number, brand.
  - Prediction: L1's C-10 advantage is larger for model-number and brand queries, and the flip is larger for tail
    queries than for head queries.
  - Strata with fewer than 100 queries are reported but not tested.
  - These tests sit outside the H1–H6 family and are labelled exploratory-with-prediction.
- **Stage 11 (cost):** index size, build time and query latency per system. Latency needs a quiet machine; the owner
  is told before it starts.
- **Stage 12:** the write-up. Query autocomplete is out of scope and named as the obvious follow-up. So is corpus
  size (see the notes' Limitations).

## 8. Integrity and its limits

- This file's hash and every criteria file's hash are self-recorded in `logs/criteria_hashes.log`, with system-clock
  timestamps. That proves the file was not changed after the logged hash, but not when the hash was made.
- An external timestamp (for example, committing this file and pushing it before Stage 5 starts, or an OpenTimestamps
  proof) would close that gap. It is the owner's call; Claude does not commit or push.

---

## Amendment 1 (POST-HOC, written after the Stage 5 STOP, 2026-12-09)

**This amendment was written after the Stage 5 result was known.** It does not edit any text above.

**What happened.**
- The dense gate missed upward: nDCG@10 0.6137 against the target 0.5288 (`simple-all-MiniLM-L12-v2-zero-shot`),
  tolerance 0.02, on all 186 judged topics.
- The stop rule was written to catch a broken harness.
- BM25 reproduced within 0.0016 (0.6556 against 0.6540) on the same qrels, topics and scoring.
- The owner-ordered checks on the existing dense run (2026-12-09) found no restriction to judged products:
  - Retrieval was over all 1,118,658 documents, and every topic returned 100 results.
  - 7,803 of the 18,326 distinct retrieved docids appear in no qrels entry.
  - Hole@10 is 11.4%.
  - The dense retrieval path reads no qrels, topic filter or judged-document list. The qrels select only the 186
    evaluated topic ids and are used in scoring.

**One diagnostic will run.**
- Model: all-MiniLM-L12-v2 (revision a50ef00143), on the same collection
  (`data/pyserini-simple/collection.jsonl.gz`, sha256 d7f46d94…).
- Text: each document's text is taken as title + " " + text, parsed out of the JSON wrapper in `contents`.
- Model defaults: mean pooling, max_seq_length 128, normalised. Nothing is tuned.
- Exact search, top 100, ties by docid ascending, scored on all 186 topics with trec_eval 9.0.7 `-c -m ndcg_cut.10`.
- Operational detail: a document whose parsed title + " " + text is empty after stripping is excluded, as in
  Stage 3 clarification 1.

**Interpretation, fixed now.**
- Within 0.02 of 0.5288 means "gap explained by input format".
- Otherwise: "gap unexplained".

**Decision, fixed now and independent of the diagnostic.**
- The project continues to Stage 6.
- The dense non-reproduction is reported in the write-up as a finding and a limitation.
- The harness is described as validated on BM25 only, with dense checked internally (MPS/CPU agreement and the checks
  above).

**Everything else in this pre-registration is unchanged.**

---

## Amendment 2 (POST-HOC, 2026-12-09, written after Stage 6)

**This amendment was written after Stage 6 results were seen.** It does not edit any text above.

**What was seen.**
- Stage 6 computed TREC Hole@10 for D2 and D3 at the owner's instruction: the Stage 6 prompt asked for Hole@10 on
  TREC 2023 and 2024 for every dense system.
- These are the quantities H5a and H5b test, so the direction of both was seen before Stage 8.
- ESCI Hole@10 for D1 to D3 was also computed. That reveals part of H4's input: E_s for the dense systems.
- M_s, which needs nDCG under C-10 and R-10, is still unseen. No nDCG has been computed for any Stage 6 system.

**H5a and H5b.**
- They stay in the Holm family of 11 and run exactly as pre-registered.
- They are labelled "direction seen before testing" everywhere they appear.
- They are not removed from the family, because removing them would loosen the threshold for the other tests.

**Unaffected:** H1, H2a, H2b, H3a, H3b and H6a to H6c. No input to them has been computed.

**Standing rule from now on.**
- Stages 7 onward produce run files only.
- Every metric is computed in Stage 8 or later, in the stage that tests it.

**Everything else in this pre-registration, including Amendment 1, is unchanged.**
