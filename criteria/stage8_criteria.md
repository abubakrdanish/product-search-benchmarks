# Stage 8 criteria: the 11 confirmatory tests (v2)

**v2, 2026-12-10.** It supersedes v1 (sha256 5d51a3ae5f0a8c663c6a135ed37ad791791477e0e7cbc847f9bf76ea7f4b50fa, kept
unchanged as `criteria/stage8_criteria_v1.md`). Both were written before any Stage 8 computation.

**The only change from v1** is that the bootstrap τ distribution for H6a and H6b is bias-corrected before the
one-sided p-value is computed. It affects the H6a and H6b "Holm p" lines and C7.
- **Why:** v1 itself noted that resampling queries adds noise to both rankings, which pulls bootstrap τ* below the
  full-data τ̂. That makes H6a harder and H6b easier to pass, for reasons unrelated to the hypotheses.
- **What the correction does:** shifting each draw by (τ̂ − mean τ*) centres the bootstrap distribution on τ̂.
- **Other rules:** the full-data τ̂ must still meet the 0.8 threshold, as in v1. Nothing else changed.
- **Who:** the owner's decision, made before any metric was computed.


Written 2026-12-10, before any Stage 8 computation. Hashed into `logs/criteria_hashes.log`.

Governed by `PREREGISTRATION.md` (sha256 61b546dd…: the original §1–§8, Amendment 1, Amendment 2), §4 (definitions),
§5 (statistics) and §6 (hypotheses). Where those sections fix a rule, it is restated here, not changed. Every rule
they leave undefined is listed in **Part C** with the choice made, and is fixed here before any metric is computed.

Inputs (all built before this file):
- L1: `runs/stage3/*-bm25.run`, `runs/stage7/*-rerank-L1.run`.
- L2: `runs/stage7/*-L2.run`.
- D1–D3: `runs/stage6/`.
- Hybrids: `runs/stage7/*-H-*`.
- α values: locked in `results/stage7_alpha.json`, sha256 f701f0cc…

---

## Part A: common rules

**A1. Systems.** The 11 systems are L1, L2, D1, D2, D3, H-RRF-D1/D2/D3 and H-WSF-D1/D2/D3, as built in Stages 3, 6
and 7.

**A2. Definitions (§4).**
- **R-10:** each system's rerank run over the query's judged list, nDCG@10.
- **C-10:** each system's catalogue retrieval run (top 100), nDCG@10, with unjudged documents at gain 0.
- R-full is not used by any of the 11 tests.

**A3. Gains (§4).**
- WANDS: Exact 2, Partial 1, Irrelevant 0.
- ESCI: paper gains, E 100 / S 10 / C 1 / I 0, for every test.
- TREC: no TREC test uses nDCG. For Hole@10, grade −1 counts as judged.

**A4. Scoring.**
- trec_eval 9.0.7 with `-c -m ndcg_cut.10` through `psb/evalkit.py`. Per-query values are taken from trec_eval and
  their mean is checked against trec_eval's own "all" line.
- **Hole@10:** the share of a query's top 10 in the C-10 run with no judgment at any grade.

**A5. Query sets.**

| Set | Queries | n |
|---|---|---|
| WANDS-test | the 360 WANDS queries outside the tuning fold (`default_rng(20261208).permutation` of sorted ids, positions 121–480), minus any query with no judgment of gain > 0 (see C3) | 359 (1 excluded) |
| ESCI | ESCI-small US test queries with at least one gain > 0 judgment | 8,956 (0 excluded) |
| TREC23 | judged topics | 186 |
| TREC24 | judged topics (**80 topics, LLM-generated queries**) | 80 |

No metric is ever computed on the WANDS tuning fold in Stage 8.

**A6. Bootstrap (§5).**
- 10,000 resamples of queries with replacement, generator `numpy.random.default_rng(20261208)`, created afresh for
  each test.
- Paired where queries are shared: one draw of query indices is applied to every quantity in that test.
- Unpaired between TREC years (C5).
- 95% CIs are percentile intervals (2.5th and 97.5th).

**A7. Two-sided bootstrap p-value for a mean difference Δ (§5).**
- p = min(1, 2 · min((#{Δ* ≤ 0} + 1)/(B + 1), (#{Δ* ≥ 0} + 1)/(B + 1))), with B = 10,000 (see C1).

**A8. Holm–Bonferroni (§5).**
- The 11 raw p-values p_1 … p_11 are sorted ascending.
- Adjusted p_(i) = max over j ≤ i of min(1, (11 − j + 1) · p_(j)).
- A test **passes Holm** if its adjusted p ≤ 0.05.
- Unadjusted CIs and raw p-values are also reported.

**A9. "Holds" (§5).** A test holds only if it passes Holm AND its effect meets its materiality rule. Materiality is
0.01 nDCG (absolute) for score differences and 2 pp for Hole@10 differences. Thresholded statistics use the stated
threshold (H4, H6).

**A10. Flip criterion (§5), for a pair (A, B) between definitions X and Y on one query set.** A flip is detected only
if all of these hold:
- the paired mean differences Δ_X = A − B under X and Δ_Y = A − B under Y have opposite signs;
- both 95% CIs exclude 0;
- both |Δ| ≥ 0.01;
- the flip p-value (C2) passes Holm.

**A11. "No flip" predictions (§5).** H1, H3a and H3b can only be reported as **"flip not detected"** or **"flip
detected (prediction fails)"**. Absence is never claimed. Their p-values sit in the Holm family whatever the outcome.

---

## Part B: the 11 tests

### H1: does the ESCI flip occur on WANDS? (prediction: no flip)
- **Systems:** D1 against L1, Δ = D1 − L1.
- **Collection and queries:** WANDS-test (359).
- **Definitions:** X = R-10, Y = C-10.
- **Statistic:** the paired mean differences Δ_R10 and Δ_C10, with their CIs from one joint bootstrap.
- **Holm p:** the flip p-value (C2).
- **Outcome:** "flip detected (prediction fails)" if A10 is met; otherwise "flip not detected".

### H2a, H2b: does the flip hold for D2 and D3 on ESCI? (prediction: yes)
- **Systems:** H2a D2 − L1; H2b D3 − L1.
- **Collection and queries:** ESCI (8,956), paper gains.
- **Definitions:** X = R-10, Y = C-10.
- **Statistic:** as H1.
- **Holm p:** the flip p-value (C2).
- **Holds:** if A10 is met.

### H3a, H3b: does the flip hold for the hybrids on ESCI? (prediction: no flip)
- **Systems:** H3a H-RRF-D1 − L1; H3b H-WSF-D1 − L1.
- **Collection, queries, definitions, statistic and Holm p:** as H2.
- **Outcome:** as H1.

### H4: does each system's move track its Hole@10? (prediction: ρ ≤ −0.6)
- **Systems:** all 11. L1 is the reference point, so E_L1 = 0 and M_L1 = 0, and it is included (C6).
- **Collection and queries:** ESCI (8,956), paper gains.
- **Quantities (§6):**
  - Hole excess: E_s = Hole@10_s − Hole@10_L1, both on C-10 runs over the ESCI query set.
  - Move: M_s = (C-10_s / C-10_L1) − (R-10_s / R-10_L1), from mean nDCG@10.
- **Statistic:** Spearman ρ(E, M) over the 11 systems, with average ranks for ties.
- **Holm p:** a two-sided permutation p-value: 100,000 permutations of M against E, generator
  `default_rng(20261208)`, p = (#{|ρ*| ≥ |ρ_obs|} + 1)/(100,000 + 1) (C6).
- **Holds:** if it passes Holm AND ρ_obs ≤ −0.6.

### H5a: pooling crossover for TAS-B (prediction: D2 Hole@10 higher in 2023 than 2024)
**Label: "direction seen before testing"** (Amendment 2). Every table and sentence reporting H5a carries this label.
- **System:** D2.
- **Queries:** TREC23 (186) and TREC24 (80), unpaired.
- **Statistic:** Δ = Hole@10_2023 − Hole@10_2024. The CI comes from an unpaired bootstrap (C5).
- **Holm p:** the two-sided bootstrap p (A7) on the unpaired Δ*.
- **Holds:** if it passes Holm, the CI excludes 0, and Δ ≥ +2 pp (the predicted direction).

### H5b: a model in neither pool against pooled MiniLM on 2023 (prediction: D3 above D1)
**Label: "direction seen before testing"** (Amendment 2).
- **Systems:** D3 against D1.
- **Queries:** TREC23 (186), paired.
- **Statistic:** Δ = Hole@10_D3 − Hole@10_D1, with a paired bootstrap CI.
- **Holm p:** the two-sided bootstrap p (A7).
- **Holds:** if it passes Holm, the CI excludes 0, and Δ ≥ +2 pp.

### H6: "the same systems, scored twice" (WANDS-test, C-10)
Every one of the 11 systems' C-10 runs is scored on WANDS-test against three judgment sets:
- **Full:** all WANDS judgments.
- **S-rand:** 16 randomly kept judgments per query (C8).
- **S-pool1:** judgments kept only on L1's top 16 (C9).

S-rand and S-pool1 simulate sparse judging and a one-system lexical pool. They are not a model of any company's
engine.

#### H6a (prediction: ranking preserved under S-rand)
- **Statistic:** Kendall τ-b between the 11 systems' mean C-10 nDCG@10 under Full and under S-rand.
- **CI:** a joint bootstrap over queries. Each resample recomputes all 22 means and then τ.
- **Holm p:** one-sided, against 0.8, on bias-corrected draws τ*_c = τ* + (τ̂ − mean τ*): p = (#{τ*_c < 0.8} + 1)/(B + 1) (C7).
- **Holds:** if it passes Holm AND τ_obs ≥ 0.8.

#### H6b (prediction: ranking not preserved under S-pool1)
- **Statistic and CI:** as H6a, with S-pool1.
- **Holm p:** one-sided, on the same bias-corrected draws: p = (#{τ*_c ≥ 0.8} + 1)/(B + 1) (C7).
- **Holds:** if it passes Holm AND τ_obs < 0.8.

#### H6c (prediction: under S-pool1, each Dk loses more than L1)
- **Systems:** D1, D2 and D3, each against L1. The hybrids are reported descriptively, outside the family (C10).
- **Statistic:**
  - Relative change r_s = (S-pool1 mean − Full mean) / Full mean, each a mean C-10 nDCG@10 over WANDS-test.
  - For each k: δ_k = r_Dk − r_L1, with a paired joint bootstrap (one draw of queries for all quantities).
- **Holm p:** intersection-union, p = max over k of p_k, where p_k is the two-sided bootstrap p (A7) for δ_k (C10).
- **Holds:** only if all three of the following are true for every k, AND the test passes Holm:
  - δ_k < 0;
  - its CI excludes 0;
  - δ_k ≤ −0.01 (C10).

---

## Part C: rules the pre-registration leaves undefined (choice fixed here)

**C1. The bootstrap p-value formula.** §5 says only "bootstrap p-values (two-sided) from the same resamples".
- *Choice:* the A7 formula, with the +1 correction so that p is never 0.
- With B = 10,000, the smallest attainable p is about 2.0e-4. Holm × 11 then gives about 2.2e-3, so the resolution
  is sufficient.

**C2. The p-value for a flip test** (two conditions, opposite signs).
- *Choice:* an intersection-union test from one joint bootstrap of queries (the same resampled indices for X and Y).
  - If Δ_X and Δ_Y have the same sign, or either is exactly 0, then p_flip = 1.
  - Otherwise p_flip = max(p_X, p_Y), where each is the two-sided A7 p-value of its own Δ.
- *Reason:* a flip needs both differences to be non-zero in opposite directions. The intersection-union test is valid
  for a conjunction without further correction, and the max is its p-value.
- The CI and materiality conditions of A10 apply in addition.

**C3. Queries with no positive gain.** WANDS-test has 1, ESCI has 0.
- *Choice:* excluded from every definition, judgment set and system in that test. nDCG is undefined for them, and
  excluding them keeps the R-10 and C-10 sets identical, so the comparisons are paired.
- The excluded WANDS query id is logged.

**C4. Gains and test set for ESCI.** *Choice:* paper gains for every confirmatory test, as §4 calls them primary. The
released-code gains are a sensitivity analysis reported outside the family.

**C5. Unpaired bootstrap for H5a.**
- *Choice:* in each of the 10,000 resamples, draw the 186 TREC23 topics and the 80 TREC24 topics independently with
  replacement, from one generator `default_rng(20261208)`: TREC23 indices first, then TREC24, within each resample.
- Δ* is the difference of the two resampled means.

**C6. H4 details.**
- *Choices:*
  - L1 is included as the 11th point at (0, 0), since §6 says "across the 11 systems".
  - Hole@10 and the nDCG means are taken over the same ESCI query set (8,956).
  - The permutation test is two-sided on |ρ|. It is not one-sided, because §5's convention is two-sided, and this is
    the conservative reading.
  - ρ is Spearman with average ranks.
- *Consequence:* the threshold ρ ≤ −0.6 is applied to ρ_obs, in addition to Holm.
- Note: E_s for the dense systems was seen in Stage 6 (Amendment 2). M_s has not been computed.

**C7. H6a and H6b: τ against 0.8 (changed in v2).**
- *Choices:*
  - The statistic is Kendall τ-b (ties in means are possible).
  - **Bias correction (v2):** each bootstrap draw is shifted, τ*_c = τ* + (τ̂ − mean over draws of τ*), where τ̂ is
    the full-data τ-b. The shift is the same for every draw.
  - The p-value is one-sided, the share of bias-corrected draws on the wrong side of 0.8, with the +1 correction.
  - The full-data τ̂ must also meet the threshold: ≥ 0.8 for H6a, < 0.8 for H6b.
  - The 95% percentile CI of the uncorrected τ* is reported, as in v1. The shift (τ̂ − mean τ*) is reported beside
    it.
- *Remaining limitation:* with 11 systems τ takes at most 56 distinct values, so the p-value is coarse. The shift
  corrects the location of the bootstrap distribution, not its spread.

**C8. S-rand construction.**
- *Choice:*
  - One fixed draw, generator `default_rng(20261208)`.
  - Queries are taken in ascending integer id over WANDS-test, and the 1 excluded query (C3) is skipped.
  - For each query: `rng.choice(sorted(judged docids, as strings), size=16, replace=False)`, over judgments of any
    grade, including Irrelevant.
  - A query with fewer than 16 judgments keeps all of them. There are 7 such queries in WANDS-test.
- Documents not kept become unjudged, so they score gain 0 under C-10.
- **Applied to:** the C-10 runs of all 11 systems.

**C9. S-pool1 construction.**
- *Choice:*
  - For each query, take L1's C-10 run (`runs/stage3/wands-bm25.run`) and its top 16 documents.
  - Keep the full-set judgment for each of those 16 that is judged. Those that are unjudged stay unjudged.
  - Remove every other judgment.
- A query that ends up with no positive-gain judgment keeps its place in the query set. Every system then scores 0 on
  it, and this is logged. Keeping it, rather than re-excluding it, holds the three judgment sets on identical queries.
- The same rule applies to S-rand.

**C10. H6c: combining three systems, its materiality, and the hybrids.**
- **Combination.** *Choice:* intersection-union, p = max(p_1, p_2, p_3). Holding requires all three conditions for
  every k.
- **Materiality.** §5's 0.01 is in absolute nDCG, but H6c's statistic is a difference of relative changes. *Choice:*
  δ_k ≤ −0.01 (one percentage point of relative change). The absolute loss differences are reported beside it.
- **Scope.** "Dense and hybrid systems" appear in §6's prediction text, but §5 defines H6c as one test over the three
  Dk. *Choice:* the test is the three Dk only. The six hybrids' r_s − r_L1 is reported descriptively, outside the
  family.

**C11. Bootstrap generator per test.** *Choice:* a fresh `default_rng(20261208)` per test, as A6 says. Tests on the
same query set therefore share resampled indices. This is a convention; it does not change the inference.

**C12. Rerank run depth for R-10.** *Choice:* the rerank runs contain the whole judged list, and nDCG@10 uses their
top 10. The ideal DCG is computed from all judged gains, as trec_eval does.

**C13. Reporting order.** All 11 raw p-values are computed before any Holm adjustment is looked at. Results are
written to `results/stage8_tests.json`, aggregates only, as one table:
- test, statistic, CI, raw p, Holm-adjusted p, materiality met, holds or outcome label;
- the label "direction seen before testing" on H5a and H5b.

Per-query values stay local.

---

## Part D: what Stage 8 does not do

- No test outside the 11, except the sensitivity and descriptive items named in C4 and C10. Those are labelled as
  outside the family.
- No change to any run, α value or system.
- TREC 2023 and 2024 are never pooled or averaged.
- No sentence describes any company's production search system.
