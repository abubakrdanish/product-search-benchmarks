# Can you trust product search benchmarks?

A pre-registered study of public product search benchmarks, on two counts:

1. **Queries.** Do benchmark queries look like real shopping searches?
2. **Judgments.** Are the relevance judgments complete and even-handed enough to compare lexical (BM25) and dense
   (embedding) retrieval fairly?

**Scope.** This project uses public datasets as published. Nothing in it reconstructs, models or describes the search
system of Amazon or of any other company. ESCI, AmazonQAC and the TREC Product Search collections are treated as data,
and every statement below is about those datasets and the systems we built on them. Query autocomplete is out of scope.

## The answer

- **The queries mostly look real; the weighting does not.** Apart from TREC 2023, whose LLM-generated queries differ
  on 7 of 7 dimensions, benchmark queries are broadly similar to real searches in form (ESCI and TREC 2024 run about
  one word longer). But a benchmark counts each query once, so popular searches get 2.3 to 6.2 times less weight than
  they have in real demand.
- **The judgments have large, uneven holes.** On ESCI, about two-thirds of the top 10 that BM25 or a dense model
  retrieves from the catalogue has never been judged, and the dense model's share is higher (70.9% against 66.5%).
  On TREC, the same dense model has 4.6% unjudged in 2023, when it was in the judging pool, and 13.1% in 2024, when it
  was not; the two years also differ in queries and judging depth. TAS-B, pooled only in 2024, shows the mirror
  pattern: 8.0% in 2023 against 1.5% in 2024 (direction seen before testing).
- **Which system "wins" depends on the holes.** On ESCI, MiniLM-L12 beats BM25 when reranking the judged list but
  loses when retrieving from the whole catalogue. Across 11 systems on ESCI, the more of a system's top 10 is
  unjudged, the more it loses on catalogue retrieval relative to reranking (Spearman ρ = −0.90). On WANDS, whose holes
  are even-handed, that flip is not detected. Hybrids beat every single system on catalogue retrieval on both ESCI and
  WANDS.
- **Sparse judgments pooled from one lexical system reorder the systems.** Keeping only the WANDS judgments on BM25's
  top 16 raises BM25's score by 13.9%, cuts the dense models' by 56 to 66%, and scrambles the ranking of 11 systems
  (Kendall τ = 0.27). Whether sparse judging without that pool bias is harmless is not settled here.
- **Check a benchmark before trusting a comparison on it.** Report the share of unjudged results beside every
  catalogue retrieval score, and the random-ordering floor beside every rerank score: on ESCI, randomly ordering the
  judged list already scores 0.747 of BM25's 0.820. We reproduced a published BM25 baseline but not a published
  zero-shot dense baseline (0.61 to 0.65 against 0.5288, unexplained).

## Data and licences

| Collection | Size used | Queries | Licence | Role |
|---|---|---|---|---|
| WANDS (Wayfair) | 42,994 products; 233,448 judgments | 480 (120 tuning, 360 test) | MIT | primary, well-judged and even-handed |
| ESCI, small version, US (Reddy et al. 2022) | 482,105 products | 8,956 test queries; median 16 judgments per US query | Apache-2.0 | the sparsely judged regime |
| TREC Product Search 2023 | 1,118,658 US products; 1,080,171 with non-empty text are searched | 186 judged topics (the track paper evaluates 182) | Apache-2.0 on the organisers' Hugging Face copies; no licence on the NIST pages | case study: LLM-generated queries and a narrow pool |
| TREC Product Search 2024 | as 2023 | **80 judged topics, LLM-generated queries** | as 2023 | secondary check |
| AmazonQAC (Everaert et al. 2024) | 20,000 test searches; a 39,564,859-search sample of train | reference only | CDLA-Permissive-2.0 | the only real-demand reference |

Home Depot (Kaggle) search terms were used privately for a Stage 2 side check and are excluded from this project because the competition's data-use rules could not be confirmed.

- **Nothing is redistributed.** Raw data, run files, embeddings, indexes and per-query tables stay local and are
  gitignored. The repository holds code, criteria files and aggregate results.
- **Corrections to commonly quoted facts,** found in Stage 1:
  - ESCI is Apache-2.0, not CC-BY-NC-SA.
  - The released TREC corpus has 1,118,658 US products, not 1.8 million. That figure matches ESCI's product count
    across all locales (1,802,772).
  - The TREC 2023 and 2024 queries are both LLM-generated, according to the track's own documents.
- **TREC documentation disagrees with itself.** The 2023 overview and 2024 guidelines describe one task. The 2025
  overview describes separate full-corpus and rerank categories for 2023 and 2024. Each year has one qrels set.

## Method

### Stages

| Stage | What it did | Output |
|---|---|---|
| 1 | Download, verify counts, record licences | `results/stage1_counts.json` |
| 2 | Compare benchmark queries with real demand (AmazonQAC) | `results/stage2_queries.json` |
| 3 | Hole@10 and three task definitions, BM25 against one dense model | `results/stage3_holes_summary.json`, `results/stage3_task_definitions.json` |
| 4 | Pre-registration, frozen before any confirmatory result | `PREREGISTRATION.md` |
| 5 | Harness gate: reproduce two published TREC 2023 baselines | `results/stage5_gate.json` |
| 6 | Dense runs D1 to D3 (run files and Hole@10 only) | `results/stage6_holes.json`, `results/stage6_cost.json` |
| 7 | Title-only BM25, fusion weight tuning, hybrids (run files only) | `results/stage7_alpha.json` |
| 8 | The 11 confirmatory tests, with Holm correction | `results/stage8_tests.json` |
| 9 | Does the ESCI pattern travel to WANDS? (interpretation, no computation) | this README |
| 10 | Query strata on ESCI (exploratory-with-prediction) | `results/stage10_strata.json` |
| 11 | Cost: size, build time, latency (operational, no hypotheses) | `results/stage11_cost.json` |
| 12 | This write-up | |

### Systems

All systems return the top 100; ties are broken by docid ascending. Document text is title + " " + description.

| Id | System |
|---|---|
| L1 | BM25 (Pyserini 2.5.0, k1 0.9, b 0.4), title + description |
| L2 | BM25 as L1, title only |
| D1 | all-MiniLM-L12-v2 (revision a50ef00143), cosine |
| D2 | msmarco-distilbert-base-tas-b (TAS-B, revision b12d9352e7), dot product; max_seq_length 128, a deviation from its default 512 |
| D3 | multi-qa-MiniLM-L6-cos-v1 (revision b207367332), cosine; in neither TREC pool |
| H-RRF-Dk | reciprocal rank fusion of L1 and Dk, constant 60 |
| H-WSF-Dk | weighted score fusion, per-query min-max, α·dense + (1 − α)·BM25; α locked on the WANDS tuning fold (D1 0.6, D2 0.5, D3 0.5) |

Dense search is exact (brute force). No production or commercial embedding model was tested.

### Definitions

- **R-full / R-10:** rerank each query's judged list; nDCG over the full list, or at 10.
- **C-10:** retrieve from the whole catalogue; nDCG@10, with unjudged results counted as not relevant.
- **Hole@10:** the number of unjudged results in the top 10, divided by 10.
  - `PREREGISTRATION.md` §1 (frozen) quotes Stage 3's earlier figures, which divided by the number of results
    returned: BM25 19.3% on WANDS and 67.2% on ESCI. Under ÷ 10 they are 19.1% and 66.5%. No other figure changes,
    `results/stage3_holes_summary.json` gives both computations, with CIs.
- **Gains:** WANDS Exact 2, Partial 1, Irrelevant 0. ESCI paper gains E 100, S 10, C 1, I 0, with the released code's
  gains (S and C swapped) as a sensitivity check. TREC grades 0 to 3.
- **Statistics:** trec_eval 9.0.7 with `-c`; 95% percentile bootstrap over queries, 10,000 resamples, seed 20261208;
  Holm at familywise α = 0.05 across the 11 confirmatory tests; materiality 0.01 nDCG and 2 pp Hole@10. A test holds
  only if it passes Holm and meets materiality. A prediction of "no flip" can only be reported as "flip not detected".

### Pre-registration, amendments and timestamps

Every criteria file was hashed (SHA-256) into `logs/criteria_hashes.log` before the measurement it governs. The local
log proves a file was not changed after its hash, not when the hash was made. GitHub's server-side push times, from
the repository activity API, are the external evidence; they are recorded in `logs/timestamp_proof.md`.

| File | SHA-256 | Local hash (UTC) | GitHub push (UTC) |
|---|---|---|---|
| `PREREGISTRATION.md`, original (tag `prereg-v1`) | `273da7e68d4fa2912ffd14b85e5b4efaf29fa1e50ed3feb6269febe49a0485f6` | 2026-12-08 09:11:03 | 2026-12-08 11:03:01, before any confirmatory result |
| with Amendment 1 (post-hoc) | `cd6c979055edb0f4f87268da656fdcb46d3c329131e0d550bc642c46de6adca8` | 2026-12-09 06:25:52 | 2026-12-09 07:53:45 |
| with Amendment 2 (post-hoc) | `61b546dd4e5dbd5d8eb7372d896c22842ddab780a5d8d53b5a0ba21444916885` | 2026-12-09 11:24:56 | 2026-12-09 11:25:10 |
| `criteria/stage7_criteria.md`; locked α `results/stage7_alpha.json` | `9889a0cf…`; `f701f0cc…` | 2026-12-10 09:48:36; 09:53:02 | 2026-12-10 10:27:49 |
| `criteria/stage8_criteria.md` (v2; v1 `5d51a3ae…`) | `7f871e77e545c81b5bafeb3902328ceb0aa6fd21b9d2117c47d6fc4674f2ba87` | 2026-12-10 11:12:36 | 2026-12-10 11:22:01 |
| `criteria/stage10_criteria.md` | `e313435bab2d34cd426a4134d1061c69071da0e24f3035b688e63ebe4329efec` | 2026-12-10 22:50:11 | 2026-12-11 01:54:25 |
| `criteria/stage11_criteria.md` | `5f8009e0e9859883e060dc892f407439a04f550cb92e4cc91994506200c770e3` | 2026-12-11 01:57:02 | 2026-12-12 11:11:18 |

Stage 2, 3, 5 and 6 criteria hashes are in the log (`55d15129…`, `84ecbe14…`, `16411ba5…`, `f2c9685c…`).

Only the original pre-registration was pushed before its results existed. From Stage 7 onward, criteria were hashed
locally before each run but pushed together with the results, so their pre-result status rests on the local log.

- **Amendment 1 (post-hoc, after the Stage 5 STOP).** The dense half of the harness gate failed (below). The
  amendment fixed, before running it, one diagnostic and its interpretation, and decided independently of the result
  to continue, reporting the non-reproduction as a finding and describing the harness as validated on BM25 only.
  It was hashed before the diagnostic ran but pushed after it.
- **Amendment 2 (post-hoc, after Stage 6).** Stage 6 computed TREC Hole@10 for every dense model, which exposed the
  direction of H5a and H5b before they were tested. They stay in the family of 11, labelled "direction seen before
  testing". From then on, Stages 7 onward produced run files only, and every metric was computed in the stage that
  tests it.

## Results

### Stage 2: are benchmark queries like real searches?

Reference: 20,000 AmazonQAC test searches. "Head" means a search term with popularity of at least 1,000 in the
AmazonQAC train sample. A share differs materially if the gap is at least 5 pp and its CI excludes 0. Length differs materially
if the total variation distance is at least 0.10 with a lower CI bound of at least 0.05.

| Set | Queries | Median words | Brand | Model number | Attribute | Head | Material dimensions (of 7) |
|---|---|---|---|---|---|---|---|
| Real demand (AmazonQAC test) | 20,000 | 3 | 11.4% | 0.5% | 17.6% | 15.6% | |
| TREC 2023 (judged, LLM-generated) | 186 | 8 | 36.6% | 8.6% | 49.5% | 0.0% | 7 |
| TREC 2024 (judged, LLM-generated) | 80 | 4 | 8.8% | 0.0% | 11.2% | 3.8% | 4 |
| ESCI, small version | 29,844 | 4 | 13.2% | 2.6% | 21.5% | 2.5% | 4 |
| WANDS | 480 | 3 | 2.7% | 0.2% | 26.0% | 6.7% | 4 |

- **Form is close, except TREC 2023.** ESCI and TREC 2024 do not differ materially on brand, model number or
  attribute; their difference is length (median 4 words against 3). TREC 2024's attribute gap (−6.3 pp) has a CI that
  includes 0. WANDS matches on length but has more attribute words (+8.5 pp), and its brand share is not
  interpretable (below).
- **Weighting is what differs.** Head searches are 15.6% of real searches but only 0.2% of distinct real search
  terms. Benchmarks hold more head queries than a uniform draw of distinct terms would, yet because each query counts
  once, an unweighted benchmark mean gives the head 2.3 times (WANDS), 4.1 times (TREC 2024) and 6.2 times (ESCI) less
  weight than real demand does. A system chosen on these benchmarks is chosen mostly on less popular queries.
- **Caveats.** Head share mixes popularity with time: the lookup is an exact match against 2023 searches, and older
  queries name older products. The brand lexicon comes from ESCI's own brand field, so WANDS's brand share is
  undercounted. A misspelling measure was tried and discarded (about half its flags were wrong).

### Stage 3: holes and floors

**Hole@10**, BM25 against all-MiniLM-L12-v2 (95% CI; `results/stage3_holes_summary.json`):

| Collection | Queries | BM25 | Dense | Dense − BM25 |
|---|---|---|---|---|
| WANDS | 480 | 19.1% [16.6, 21.7] | 17.2% [14.8, 19.6] | −1.9 pp [−4.0, +0.2] |
| ESCI, small version (catalogue 482,105) | 8,956 | 66.5% [65.9, 67.1] | 70.9% [70.4, 71.5] | +4.4 pp [+3.9, +5.0] |
| TREC 2023 (dense model pooled) | 186 | 0.4% [0.1, 0.8] | 4.6% [3.0, 6.4] | +4.2 pp [+2.6, +6.0] |
| TREC 2024 (dense model not pooled) | 80 | 0.0% | 13.1% [9.1, 17.4] | +13.1 pp [+9.1, +17.4] |

- WANDS is not hole-free, but it is even-handed: the two systems' hole rates are not distinguishable.
- ESCI's judgments miss about two-thirds of what either system retrieves from the catalogue, and dense misses more.
- On TREC, the same model goes from 4.6% to 13.1% unjudged between a year whose pool included it and a year whose pool
  did not. BEIR inferred this mechanism from lexical against dense systems on TREC-COVID; here the system is held
  fixed. The two years also differ in queries and judging depth.

**Floors on ESCI** (paper gains, 95% CI):

| Definition | Random ordering | BM25 | Dense |
|---|---|---|---|
| R-full (rerank judged list) | 0.7466 | 0.8198 [0.8165, 0.8230] | 0.8293 [0.8262, 0.8323] |
| R-10 | 0.5776 | 0.6949 [0.6906, 0.6993] | 0.7105 [0.7062, 0.7146] |
| C-10 (catalogue retrieval) | < 0.0001 | 0.2956 [0.2898, 0.3016] | 0.2710 [0.2654, 0.2765] |

- **Published rerank scores on ESCI are mostly floor.** Randomly ordering each judged list scores 0.747. The widely
  quoted BM25 figure of about 0.82 is 0.07 above that.
- **Published ESCI BM25 numbers differ because they measure different things.** Values from 0.08 to 0.82 found in the
  literature split by task (rerank or catalogue retrieval), depth (full or @10) and query set.
- **The winner depends on the definition:** dense is above BM25 on both rerank definitions and below it on catalogue
  retrieval, with non-overlapping CIs. Stage 8 tests whether this generalises.

### Stage 5: a published dense baseline did not reproduce

The gate reproduced two TREC 2023 baselines on the track's own collection, using the published settings or, where
none were documented, the model's defaults.

| Baseline | Published | Ours | Tolerance | Verdict |
|---|---|---|---|---|
| BM25 (Pyserini, simple collection) | 0.6540 | 0.6556 [0.615, 0.695] | ± 0.005 | pass |
| all-MiniLM-L12-v2, zero-shot | 0.5288 | 0.6137 [0.572, 0.654] | ± 0.02 | **miss (STOP)** |

- The miss is upward and unexplained. Checks found no restriction to judged documents; retrieval covered all
  1,118,658 documents.
- No subset of 182 of the 186 topics explains it: every 182-topic mean lies between 0.6052 and 0.6272.
- The diagnostic fixed by Amendment 1 (plain text instead of the JSON-wrapped text) scored 0.6448, further from the
  target: "gap unexplained".
- **The gate's verdict remains STOP.** The project continued under post-hoc Amendment 1, so the harness is validated
  on BM25 only. Dense is checked internally (CPU and MPS agree; full-collection retrieval).

### Stage 8: the 11 confirmatory tests

Holm across all 11. R-10 and C-10 differences are system minus L1.

| Test | Effect [95% CI] | Raw p | Holm p | Verdict |
|---|---|---|---|---|
| H1: D1 − L1, WANDS test (359) | R-10 −0.0117 [−0.0284, +0.0053]; C-10 +0.0134 [−0.0099, +0.0379] | 0.267 | 1.000 | flip not detected |
| H2a: D2 − L1, ESCI | R-10 +0.0091 [+0.0055, +0.0128]; C-10 −0.0277 [−0.0322, −0.0229] | 0.0002 | 0.002 | does not hold (R-10 below 0.01) |
| H2b: D3 − L1, ESCI | R-10 +0.0071 [+0.0032, +0.0110]; C-10 −0.0424 [−0.0475, −0.0373] | 0.0002 | 0.002 | does not hold (R-10 below 0.01) |
| H3a: H-RRF-D1 − L1, ESCI | R-10 +0.0190 [+0.0166, +0.0214]; C-10 +0.0351 [+0.0317, +0.0385] | 1.000 | 1.000 | flip not detected (same sign) |
| H3b: H-WSF-D1 − L1, ESCI | R-10 +0.0248 [+0.0219, +0.0277]; C-10 +0.0320 [+0.0281, +0.0359] | 1.000 | 1.000 | flip not detected (same sign) |
| H4: holes against definition move, 11 systems, ESCI | Spearman ρ = −0.900 (threshold ≤ −0.6) | 0.0004 | 0.002 | holds |
| H5a: D2 Hole@10, TREC 2023 − 2024 (*direction seen before testing*) | +6.5 pp [+4.1, +9.1] | 0.0002 | 0.002 | holds (direction seen before testing) |
| H5b: Hole@10 D3 − D1, TREC 2023 (*direction seen before testing*) | +2.7 pp [+1.3, +4.2] | 0.0002 | 0.002 | holds (direction seen before testing) |
| H6a: ranking kept under random sparse judgments (S-rand) | τ = 0.564 [0.091, 0.818] | 0.912 | 1.000 | does not hold |
| H6b: ranking not kept under BM25-pooled judgments (S-pool1) | τ = 0.273 [0.164, 0.418] | 0.0001 | 0.001 | holds |
| H6c: dense loses more than L1 under S-pool1 | D1 −0.787; D2 −0.702; D3 −0.798 (all CIs exclude 0) | 0.0002 | 0.002 | holds |

- **H2:** for TAS-B and the L6 MiniLM the ESCI pattern is present (opposite signs, both CIs exclude 0), but their
  rerank advantage over BM25 is under the 0.01 materiality threshold, so H2a and H2b do not hold.
- **H3:** the hybrids beat BM25 on both definitions. On both collections, every hybrid beats every single system on
  catalogue retrieval.
- **H4** is the central result: across 11 systems on ESCI, the more a system's top 10 is unjudged relative to BM25,
  the more it loses on catalogue retrieval relative to reranking.
- **H5a and H5b** support pool membership as a driver of holes: TAS-B, pooled only in 2024, has more holes in 2023
  (8.0% against 1.5%), the mirror of MiniLM; a model in neither pool has more holes than the pooled MiniLM in 2023.
  Their directions were seen before testing (Amendment 2).
- **H6:** keeping only judgments on BM25's top 16 raises BM25's catalogue score by 13.9% and cuts the dense models' by
  56 to 66%. Keeping 16 random judgments per query also scrambles the ranking, but only because every system's score
  falls to 0.065 to 0.076: at about 3% of a WANDS query's judgments, almost nothing in any top 10 is judged. H6a's
  failure is a floor effect, not evidence about sparsity as such.
- **Unexpected:** title-only BM25 (L2) beats L1 on catalogue retrieval on both collections (ESCI 0.323 against 0.296;
  WANDS 0.701 against 0.678).

**Stage 9: does the ESCI pattern travel to WANDS?** No, as predicted. On ESCI, dense is above BM25 on reranking
(+0.016) and below on catalogue retrieval (−0.025). On the WANDS test fold the flip is not detected: the point
estimates lean the other way but neither CI excludes 0. We attribute the difference to judgment density, on the
strength of H4 and H6c, and because WANDS's holes are even-handed. WANDS and ESCI also differ in retailer, catalogue,
query source and labels, so judgment sparsity and pooling are shown sufficient to produce the pattern, not the only
cause. Because of H6a's floor, whether sparse judging without pool bias would have kept the ranking is inconclusive.

### Stage 10: query strata on ESCI (exploratory-with-prediction)

D1 against L1 on the 8,956 ESCI test queries, classified with the frozen Stage 2 rules. A = L1's catalogue advantage
(C-10 L1 − C-10 D1); F = flip size (how much better dense does relative to BM25 on reranking than on catalogue
retrieval). Holm across these 3 tests only; they sit outside the confirmatory family.

| Test (exploratory-with-prediction) | Strata (n) | Δ [95% CI] | Raw p | Holm p | Verdict |
|---|---|---|---|---|---|
| S10a: A larger for model-number queries | 230 against 8,726 | +0.084 [+0.046, +0.123] | 0.0002 | 0.0006 | holds |
| S10b: A larger for brand queries | 1,194 against 7,762 | −0.026 [−0.042, −0.010] | 0.002 | 0.004 | does not hold: reversed |
| S10c: F larger for tail than head queries | 1,655 against 269 | +0.041 [+0.012, +0.071] | 0.006 | 0.006 | holds |

- **The brand prediction was wrong.** BM25's catalogue advantage is close to zero on brand queries (0.002) and 0.028
  on the rest. The brand lexicon comes from ESCI's own brand field, so "brand query" here means a brand the catalogue
  carries often, and those queries are better judged for both systems.
- **Head queries show no flip:** dense is ahead of BM25 on both definitions (n = 269, wide).
- **Descriptive, noticed after the results:** BM25's catalogue advantage tracks the gap in unjudged results between
  the two systems (model-number queries: dense has 16.0 pp more holes, A = 0.106). This is an observation, not a
  test.
- Sensitivity checks (tail or unseen against head; released-code gains) keep every direction.

### Stage 11: cost (one machine, indicative only)

Apple M4 (4 performance and 6 efficiency cores), 24 GB RAM, macOS 27.2.1, on AC power, with pre-timing quiet-machine
checks passed at start and end. One process, one query at a time, 50 warm-up queries, 3 timed repeats; median and p95
across 1,000 ESCI queries or all 266 TREC queries. **Dense latency includes query encoding.** Hybrids are end to end:
BM25, then dense on CPU, then fusion.

| Collection | System | Size on disk | Build or encode | CPU median | CPU p95 | MPS median |
|---|---|---|---|---|---|---|
| ESCI | L1 | 56 MB | 9.7 s | 0.9 ms | 1.2 ms | |
| ESCI | L2 | 28 MB | 4.0 s | 0.8 ms | 1.0 ms | |
| ESCI | D1 | 741 MB | 14.0 min | 20.8 ms | 22.0 ms | 14.6 ms |
| ESCI | D2 | 1,481 MB | 23.3 min | 36.1 ms | 37.5 ms | 20.0 ms |
| ESCI | D3 | 741 MB | 7.4 min | 17.4 ms | 18.6 ms | 12.5 ms |
| ESCI | H-RRF-D1 / H-WSF-D1 | 796 MB | 14.2 min | 22.2 / 22.4 ms | 23.6 / 23.7 ms | |
| ESCI | H-RRF-D2 / H-WSF-D2 | 1,537 MB | 23.5 min | 37.2 / 37.3 ms | 38.6 / 38.7 ms | |
| ESCI | H-RRF-D3 / H-WSF-D3 | 796 MB | 7.6 min | 18.5 / 18.5 ms | 19.8 / 19.8 ms | |
| TREC | L1 | 187 MB | not recorded | 1.5 ms | 2.9 ms | |
| TREC | L2 | 47 MB | 6.9 s | 1.3 ms | 2.1 ms | |
| TREC | D1 | 1,659 MB | 41.7 min | 38.5 ms | 40.7 ms | 24.2 ms |
| TREC | D2 | 3,318 MB | 69.3 min | 65.1 ms | 68.0 ms | 38.3 ms |
| TREC | D3 | 1,659 MB | 22.4 min | 34.1 ms | 36.8 ms | 21.6 ms |

- BM25 is roughly 20 to 45 times faster per query than exact dense search on CPU. MPS cuts dense latency by 28 to
  45%. Fusion adds about 1 to 1.5 ms over the dense system alone.
- Build and encode times are earlier records taken under different conditions, so they are rough. Model weights
  (133, 265 and 91 MB for D1 to D3) are not in the sizes.
- The timed lists matched the run files exactly for BM25, and at top 10 for 98.8 to 100% of queries for dense and
  hybrid systems. The remaining differences are consistent with float-level reordering of near-tied documents between
  batched and single-query search; we did not check further.

## What we got wrong

- **Errors in the original brief:** ESCI's licence (Apache-2.0, not CC-BY-NC-SA); the TREC corpus size (1,118,658,
  not 1.8 million); the dense target (0.4763 is a fine-tuned run, the zero-shot one is 0.5288); a CatA/CatB split
  asserted from a later overview that contradicts the earlier years' own documents; and "WANDS is densely judged,
  holes minimal" (about 20% of its top 10 is unjudged, but evenly).
- **TREC 2024 queries:** we first wrote that their origin was unknown. The track's documents say they are
  LLM-generated.
- **Stage 2:** the model-number rule contradicted itself (caught by a unit test before any result); the misspelling
  measure was frozen without a precision check and then discarded; the gate counted correlated dimensions as
  independent; and the head-share headline was first read as under-sampling when it is a weighting effect.
- **Stage 5:** the criteria fixed the dense input text without flagging it as the largest undocumented risk, and the
  pre-registration had no fallback for a miss caused by undocumented settings. The gate stopped; the project
  continued only by a post-hoc amendment.
- **Stage 6:** computing TREC Hole@10 for every dense model exposed H5a and H5b before testing. This should have been
  flagged when the criteria were written.
- **Stage 8:** the Hole@10 denominator for queries with fewer than 10 results was not pinned, and Stages 3 and 8 used
  different conventions (H4 is unaffected). S-rand's 16 judgments were pre-registered without checking that this is
  about 3% of a WANDS query's judgments, so H6a tested a floor.
- **Stage 10:** the brand prediction was wrong, and significantly so.
- **Stage 11:** Stage 3 did not log TREC BM25's index build time. A first timing run was spoiled when the laptop was
  moved mid-run, and its kill did not take; the pre-timing check caught the leftover process, and the run was
  discarded.

## Limitations

- **Corpus size.** The largest collection here has 1,118,658 products. A large retailer's catalogue is in the hundreds
  of millions by third-party estimates. Corpus size is known to move retrieval measurements in other domains; how it
  moves these was not measured, and the direction of any bias is unknown.
- **The harness is validated on BM25 only.** The published zero-shot dense baseline did not reproduce, and the gap is
  unexplained.
- **TREC queries are LLM-generated in both years,** and the two years differ in pools, queries and judging depth, so
  the pool-membership evidence does not fully control for the year. TREC 2024 has only 80 topics. The track paper
  evaluates 182 of 2023's 186 topics, for an undocumented reason.
- **H5a and H5b were tested with their direction already seen.** H6a hit a floor, so sparsity without pool bias is
  untested.
- **Stage 10 is exploratory-with-prediction,** and its brand rule is built from ESCI's own catalogue.
- **The real-demand reference is one dataset (AmazonQAC),** and its head share mixes popularity with time drift.
- **Systems are small, off-the-shelf models with exact search.** TAS-B runs at max_seq_length 128, not its default
  512. No production or commercial embedding model was tested, and no approximate index was built.
- **Latency comes from one laptop** and is indicative only.

## Follow-ups

- **Corpus size.** Subsample the corpus and measure the trend. Left out on purpose: subsampling changes which judged
  products remain, and extrapolating two orders of magnitude to a real catalogue would not be supportable.
- **Query autocomplete.** Out of scope by design, and the obvious next question for the query side.

## How to reproduce

Hardware used: Apple M4, 24 GB RAM. Dense encoding of all collections takes several hours.

1. **Environment.**
   - Python 3.12 in `.venv`, then `.venv/bin/python -m pip install -r requirements.txt` (exact pinned versions of
     the packages the scripts import). transformers 5.27.0 was the version pip resolved.
   - OpenJDK 21 (Temurin 21.0.13) unpacked at `tools/jdk21`. The scripts set `JAVA_HOME` to it.
   - trec_eval 9.0.7 built at `tools/trec_eval-src/trec_eval`.
2. **Data.** `bash scripts/stage1_download.sh`, then `.venv/bin/python scripts/stage1_verify.py`. Everything lands
   in `data/raw/` (gitignored). The Stage 5 collection comes from the track's Hugging Face corpus repository.
3. **Stages,** each with `.venv/bin/python`:

```
scripts/stage2_sample_amazonqac.py        # streams a sample of AmazonQAC train
scripts/stage2_queries.py
scripts/stage3_build.py wands             # then esci, then trec
scripts/stage3_analysis.py
scripts/stage3_holes_summary.py           # aggregates only, both Hole@10 denominators
scripts/stage5_gate.py                    # --bm25-only for the BM25 half alone
scripts/stage5_diag_plaintext.py
scripts/stage6_dense.py                   # run under nice -n 10; resumable
scripts/stage7_build.py prep              # then hash results/stage7_alpha.json into logs/criteria_hashes.log
scripts/stage7_build.py hybrids           # refuses to run unless that hash is logged
scripts/stage8_tests.py
scripts/stage10_strata.py
scripts/stage11_cost.py --check           # quiet-machine checks only
scripts/stage11_cost.py                   # needs a quiet machine on AC power
scripts/stage11_agreement.py
```

Each script checks its criteria file's hash where the stage has one, and writes aggregates to `results/`. The seed is
20261208 throughout.
