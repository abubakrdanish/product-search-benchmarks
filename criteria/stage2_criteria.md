# Stage 2 criteria: are the benchmark queries representative?

written_utc: 2026-12-08T06:40:00Z, before any Stage 2 measurement. Stage 1 established only counts and file formats.
Known before writing, from reading the TREC 2023 overview: the 2023 test queries were generated with GPT-4 and from
sub-spans of product titles, not sampled from logs. 157 of the 926 are bare ASINs, and none of those was judged.

Rules are fixed here. Any change after a result is seen is labelled POST-HOC in the output, with its reason.

## 1. Query sets

| Set | Definition | Role |
|---|---|---|
| TREC23-judged | 2023 test queries with qrels (186) | primary |
| TREC23-all | all 926 test queries | secondary |
| TREC24-judged | 2024 test queries with qrels (80) | primary |
| TREC24-all | all 117 test queries | secondary |
| ESCI-small | US queries, `small_version == 1` (29,844), the catalogue of the biased regime | primary |
| ESCI-large | all US queries (97,345) | secondary |
| WANDS | all 480 queries | primary |
| HomeDepot | unique search terms, once the owner has downloaded them; the same rules apply | pending |

Unit: one query string per query id, so each benchmark query counts once.

## 2. Reference distribution of real demand (AmazonQAC)

- **R-test (primary).** The 20,000 `final_search_term` values of the AmazonQAC test split. The card says each row is
  randomly sampled from search logs (US, 2023-10-01 to 2023-10-14). A random sample of searches weights every term by
  how often it was searched, so this is the popularity-weighted distribution of demand.
- **R-train (popularity and vocabulary source; second estimate of demand).**
  - Sample: 46 of the 460 train row groups (10%), drawn uniformly without replacement using numpy
    `default_rng(20261208)`.
  - Only the columns `final_search_term` and `popularity` are read, by HTTP range requests. No other column and no
    other row group is fetched.
  - Each sampled row is one search; this sample serves as the second demand estimate.
  - Per distinct term, `popularity` comes from the card: "the number of occurrences of the search term before
    filtering". If a term's popularity varies across rows, take the maximum and report how many terms vary.
- **R-unique (sensitivity, tail view).** Distinct terms of R-train, each counted once.
- **Normalisation, applied to every string on both sides:** NFKC; lowercase; replace each run of whitespace with
  one space; strip.
- **Tokens:** `re.findall(r"[a-z0-9]+(?:['.\-][a-z0-9]+)*", s)` on the normalised string.

## 3. Measures (each fixed now)

1. **Length.** Words (token count) and characters (normalised string length).
   - Report the full histogram (words 1 to 15, then 16+; characters in 5-character bins, then 100+) and the
     quantiles p10, p25, p50, p75, p90.
   - Distance from R-test: total variation distance (TVD) between the capped histograms.
2. **Brand.** A query contains a brand if a lexicon entry matches whole tokens.
   - The lexicon is ESCI US `product_brand` values, normalised, that meet all of these:
     - at least 20 ESCI US products;
     - length 3 or more;
     - not purely numeric;
     - not a lowercase entry of `/usr/share/dict/words` (SHA-256 be41ad97…bab9). This excludes common words such as
       "apple" or "glass" used as brands.
   - Multi-token brands match as contiguous token sequences.
   - Known bias: the lexicon comes from an Amazon catalogue, so non-Amazon brands (WANDS, Home Depot) are undercounted.
     This is reported beside the result.
3. **Model or part number.** A token of length 4 or more containing at least one letter and at least one digit, OR
   a purely numeric token of length 5 or more.
   - Excluded: unit and size tokens matching
     `^\d+(\.\d+)?(x\d+(\.\d+)?)*(in|inch|inches|ft|cm|mm|m|oz|lb|lbs|gb|tb|mb|mah|w|v|hz|k|p|pc|pcs|pk|ct|qt|gal|ml|l|g|kg|mg|x)?$`
     (for example "1080p", "64gb", "12oz", "3x5").
   - Bare ASINs (`^b0[0-9a-z]{8}$`) are counted, and also reported separately.
4. **Attribute.** Four fixed lists, each reported separately and as "any":
   - **Colour:** black, white, red, blue, green, yellow, pink, purple, orange, brown, grey, gray, silver, gold, beige,
     navy, teal, ivory, cream, tan, maroon, burgundy, turquoise, khaki, charcoal, clear, transparent, multicolor,
     multicolored, rose, bronze, copper, olive, mint, lavender, coral, aqua.
   - **Size:**
     - tokens xs, s, m, l, xl, xxl, xxxl, 2xl, 3xl, small, medium, large, king, queen, twin, full, mini, petite,
       plus;
     - plus any numeric token followed by, or fused with, a dimension unit (in, inch, inches, ft, feet, foot, cm,
       mm, m, meter, yard, yd, oz, lb, lbs, qt, gal, gallon, ml, l, liter, litre, g, kg, quart);
     - plus `\d+(\.\d+)?x\d+`.
   - **Material:** cotton, leather, wood, wooden, metal, steel, stainless, glass, plastic, silk, wool, linen, bamboo,
     ceramic, aluminum, aluminium, polyester, velvet, marble, oak, walnut, rubber, silicone, nylon, denim, cashmere,
     brass, iron, canvas, suede, fabric, porcelain, acrylic, resin, vinyl, teak, pine, granite, concrete, wicker,
     rattan, jute, foam, microfiber.
   - **Quantity:**
     - a number fused with or followed by pack, pk, count, ct, pcs, pc, pieces, piece, set, pairs, pair, rolls, roll,
       sheets, bags, packs;
     - or "pack of N", "set of N", "box of N", "case of N";
     - or a bare multiplier token `\d+x` at the start or end.
5. **Misspelt.** A query is misspelt if any alphabetic token of length 4 or more:
   - is not a lowercase dictionary word, not a brand-lexicon token, and not a token in R-train with frequency
     ≥ 1,000;
   - AND has a candidate at Damerau edit distance 1 (one insertion, deletion, substitution or adjacent transposition)
     whose R-train token frequency is at least 100 × max(1, its own R-train frequency).
   - Token frequency counts searches in the R-train sample.
   - A precision spot-check follows: 30 flagged queries per primary set, read by eye. It is reported as descriptive
     and does not change the rule.
6. **Head versus tail.**
   - Look up each normalised query in R-train's term → popularity table.
   - Bands: **head** popularity ≥ 1,000; **torso** 100–999; **tail** 1–99 and seen in the sample; **unseen** not in
     the sample.
   - Report the share per band and the share "tail or unseen". Detection below popularity 100 is incomplete in a 10%
     sample, which is why those two bands are also reported combined.
   - The reference is R-test passed through the same lookup. Test terms are out of time (October against September),
     so R-test also has an unseen share.
7. **Vocabulary overlap.**
   - (a) **Token coverage:** the share of a set's token occurrences that appear anywhere in the R-train vocabulary.
   - (b) **Exact-query overlap:** the share of queries seen as an R-train term. This is 1 minus "unseen" in (6).
   - (c) **Demand coverage at equal size:** draw 480 queries from the set (the WANDS size), 1,000 draws with seed
     20261208, and report the mean share of R-test token occurrences whose token appears in that subsample.
     Sets smaller than 480 (TREC24) are used whole and flagged.

## 4. Uncertainty and the materiality rule

- For each share: the difference (set minus R-test), with a 95% percentile bootstrap CI. Queries are resampled
  within the set and within R-test independently, 10,000 resamples, seed 20261208.
- A dimension **differs materially** if |difference| ≥ 5 percentage points AND the CI excludes 0. For length, it
  differs materially if the TVD is ≥ 0.10 AND the TVD's 2.5th bootstrap percentile is ≥ 0.05.
- The eight headline dimensions: word length, character length, brand, model number, any attribute, misspelt,
  head share, exact-query overlap.

## 5. Gate rule (Stage 2 → 3)

- A primary set is **CLOSE** to real demand if it differs materially on 2 or fewer of the 8 headline dimensions.
- If TREC (both years) and ESCI-small are all CLOSE, the report says so plainly and recommends narrowing the project
  to the judgment question. Otherwise the project proceeds as briefed.
- WANDS is reported against the same reference. Wayfair demand is not Amazon demand, so its distance mixes retailer
  and benchmark effects, and it does not enter the gate.
- Whether any difference would change which system you pick is **not measured at Stage 2**. It is stated as a
  hypothesis for Stage 10.

## 6. Fixed, descriptive extras

- ESCI-small broken down by `shopping_queries_dataset_sources.csv` source: same measures, no gate role.
- TREC23-all with bare-ASIN queries excluded: same measures.
- The reference cross-check: R-test against the R-train row sample on every measure. A large gap means the 10% sample
  or the October test period is unrepresentative, and it is reported as such.

## Amendment 1 (pre-result), 2026-12-08T06:42:14Z

A unit-test of the rule functions on made-up strings, run before any Stage 2 measurement, showed that the
unit-exclusion pattern in 3.3 matches bare numbers (its unit suffix is optional), which would cancel the
"purely numeric token of length 5 or more" clause. Fix: a purely numeric token is judged only by the length
clause; the unit exclusion applies to tokens containing a letter. No Stage 2 result existed when this was made.

## Amendment 2 (POST-HOC), 2026-12-08T06:55:34Z

Measure 3.5 (misspelt) is DISCARDED as unreliable, after results were seen. The 30-query precision spot-check in 3.5
found roughly 18 of 30 flags correct for ESCI-small, 7 of 24 for WANDS, 2 of 12 for TREC23-judged and 2 of 4 for
TREC24-judged (read by eye). The main causes: the dictionary has no inflected forms, and brands are missing from the
lexicon. The measure is removed from the output and from the headline list, which now has 7 dimensions. The CLOSE
rule becomes "2 or fewer of 7". No gate outcome changes: misspelt was not material for any gate set (TREC23-judged
+4.2 pp, TREC24-judged +2.8 pp, ESCI-small +3.1 pp).
