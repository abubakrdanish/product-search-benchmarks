# Stage 10 criteria: strata on ESCI, D1 against L1 (exploratory-with-prediction)

Written 2026-12-11, before any Stage 10 computation. Hashed into `logs/criteria_hashes.log`.

Governed by `PREREGISTRATION.md` §7 (Stage 10), §4 and §5 (sha256 61b546dd…, with Amendments 1 and 2). Every rule
§7 leaves open is listed in Part C, with the choice fixed here.

## 1. §7 text, verbatim

> - **Stage 10:** ESCI-small, C-10 against R-10, for D1 against L1, by query property: head, torso and tail (Stage 2
>   lookup), word length (≤ 3 against ≥ 4), model number, brand.
>   - Prediction: L1's C-10 advantage is larger for model-number and brand queries, and the flip is larger for tail
>     queries than for head queries.
>   - Strata with fewer than 100 queries are reported but not tested.
>   - These tests sit outside the H1–H6 family and are labelled exploratory-with-prediction.

## 2. Data

- **Queries:** the ESCI-small US test set, 8,956 queries. All have a positive-gain judgment, so none is excluded.
- **Gains:** paper gains (E 100, S 10, C 1, I 0). Released-code gains are a sensitivity check outside the tests.
- **Runs (all existing; nothing is rebuilt):**
  - L1 C-10: `runs/stage3/esci-bm25.run`.
  - D1 C-10: `runs/stage6/esci-D1.run`.
  - L1 R-10: `runs/stage7/esci-rerank-L1.run`.
  - D1 R-10: `runs/stage6/esci-rerank-D1.run`.
- **Per-query nDCG@10:** trec_eval 9.0.7 `-c -m ndcg_cut.10` through `psb/evalkit.py`.
- **Hole@10:** unjudged in the top 10 ÷ 10 (owner's convention, 2026-12-11). It is reported beside every C-10 value.

## 3. Strata (frozen Stage 2 rules, `criteria/stage2_criteria.md` with amendments 1 and 2)

- **Classification code.** Each query is classified by the Stage 2 functions `norm`, `toks`, `has_brand`, `is_model`
  and `band`, with their constants and lookup tables, from `scripts/stage2_queries.py`.
  - That script runs at import, so the functions are copied without change into `psb/stage2_rules.py`.
  - A check asserts that the copied functions reproduce Stage 2's per-set shares for ESCI-small (in
    `results/stage2_queries.json`, to 6 decimals) before any Stage 10 metric is computed.
  - If the check fails, stop and report.
- **Popularity band (Stage 2 §6):** head, popularity ≥ 1,000; torso, 100–999; tail, 1–99 and seen in the R-train
  sample; unseen, not in the sample.
- **Word length:** the token count of the normalised query, split into ≤ 3 and ≥ 4.
- **Model number:** at least one token satisfies `is_model` (Stage 2 rule 3, with amendment 1). Against: none does.
- **Brand:** `has_brand` is true (Stage 2 rule 2, ESCI-derived lexicon). Against: false.

## 4. Per-query quantities

For each query q:
- **L1's C-10 advantage:** A(q) = C10_L1(q) − C10_D1(q).
- **Flip magnitude:** F(q) = [R10_D1(q) − R10_L1(q)] − [C10_D1(q) − C10_L1(q)].
  - This is how much better dense does, relative to BM25, when reranking the judged list than when retrieving from
    the catalogue.
  - The ESCI flip is mean F > 0, with the two bracketed differences of opposite sign.

## 5. The three tests (a separate exploratory family, not part of H1–H6)

| Test | Prediction | Statistic | Strata compared |
|---|---|---|---|
| S10a | L1's C-10 advantage is larger for model-number queries | Δ = mean A(model) − mean A(no model) | model against no model |
| S10b | L1's C-10 advantage is larger for brand queries | Δ = mean A(brand) − mean A(no brand) | brand against no brand |
| S10c | The flip is larger for tail than for head queries | Δ = mean F(tail) − mean F(head) | tail (1–99) against head |

- **CI and p:**
  - A stratified, unpaired bootstrap: in each of 10,000 resamples, each of the two strata is resampled independently
    with replacement, from one generator `default_rng(20261208)`, first stratum first.
  - The 95% percentile CI, and the two-sided p = min(1, 2·min((#{Δ* ≤ 0}+1)/(B+1), (#{Δ* ≥ 0}+1)/(B+1))), the Stage 8
    formula.
- **Multiplicity:** Holm across the 3 tests at α = 0.05, within this exploratory family only.
- **Holds:** a test holds if it passes Holm, its CI excludes 0, Δ is in the predicted direction (Δ > 0), and Δ ≥ 0.01
  nDCG (§5 materiality).
- **Minimum size:** a test runs only if **both** strata it compares have at least 100 queries. Otherwise it is
  reported as "not tested (n < 100)", with descriptive values only.
- **Label:** every Stage 10 result is labelled "exploratory-with-prediction".

## 6. Descriptive reporting (no tests)

For every stratum (head, torso, tail, unseen; ≤ 3 and ≥ 4 words; model and no model; brand and no brand), the
following are reported, with 95% bootstrap CIs (10,000 resamples, seed 20261208, within the stratum):
- n;
- mean R-10 and C-10 for L1 and D1;
- mean A and mean F;
- Hole@10 for L1 and D1.

Word length and torso carry no prediction in §7, so they are descriptive only.

## Part C: rules §7 leaves undefined (choice fixed here)

- **C1. What "tail" means.** *Choice:* the Stage 2 "tail" band alone (popularity 1–99, seen in the sample), which is
  the literal Stage 2 label.
  - "Unseen" is reported as its own stratum.
  - "Tail or unseen" is a sensitivity check outside the tests.
- **C2. "L1's C-10 advantage is larger for model-number queries": larger than what?** *Choice:* than queries without
  that property (the complement), not than the overall mean. Comparing against the complement keeps the two groups
  disjoint.
- **C3. "The flip is larger": in what quantity?** *Choice:* per-query F (section 4), compared by mean.
  - Alternatives were the sign pattern per stratum, or a ratio of means. They were not chosen: a sign pattern is not
    a magnitude, and ratios are unstable when a stratum's C-10 mean is near 0.
- **C4. The test.** *Choice:* a stratified unpaired bootstrap with the Stage 8 p-value formula. The strata are
  disjoint sets of queries, so they are unpaired.
- **C5. Multiplicity.** *Choice:* Holm across the 3 Stage 10 tests, separate from the H1–H6 family, as §7 puts them
  outside it.
- **C6. Materiality.** *Choice:* the §5 threshold of 0.01 nDCG, applied to Δ. A and F are both differences of
  nDCG@10.
- **C7. The 100-query minimum.** *Choice:* it applies to both strata of a test. "Reported but not tested" means
  descriptive values with CIs, and no p-value.
- **C8. Classification.** *Choice:* the Stage 2 functions, copied unchanged, verified against the Stage 2 shares
  before use (section 3).
  - Known limitation: the brand lexicon is built from ESCI's own `product_brand` field, so brand detection on ESCI
    queries is favourable to matches.
- **C9. Gains.** *Choice:* paper gains for the tests. Released-code gains are a sensitivity check.
- **C10. Word length.** *Choice:* the Stage 2 token count. The ≤ 3 against ≥ 4 split is descriptive only, because §7
  gives no prediction for it.
