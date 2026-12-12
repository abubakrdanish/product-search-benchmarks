# Write-up notes (working record)

Working record for the Stage 12 README. Entries are added as stages run; the README draws from them.

## Limitations

### Corpus size

The TREC Product Search corpus has 1,118,658 products (US locale; counted in Stage 1,
`results/stage1_counts.json`). That is a small fraction of a large retailer's catalogue. Third-party estimates put
the largest catalogues in the hundreds of millions, and there is no official number.

Corpus size has been shown to change retrieval measurements. In es-shard-relevance (MS MARCO v2 passages, BM25), the
same 204 topics went from 92 (45%) to 139 (68%) with an exact score tie in the top results as the corpus grew from
34M to 138M passages. That figure is for 1 shard, deterministic sort, top 11, from that project's Stage 8.
Near-duplicates drove most of the rise. Topics with a tie between near-duplicate passages went from 63 to 125, while
topics whose ties were all between non-duplicates fell from 29 to 14 (that project's pre-registered rule: SUPPORTED).

That was a different domain and a different collection, and a tie is not a relevance score. So it shows that size
moves measurements; it does not show how product search moves. A benchmark this size may therefore misstate how hard
retrieval is at production scale. **The direction of that bias is unknown here, because we did not measure it.**

## Follow-ups

### Corpus size (the obvious follow-up)

Subsample the corpus and measure the trend. This was left out deliberately, for two reasons:

- subsampling changes qrels coverage, because judged products drop out with the documents;
- extrapolating two orders of magnitude to a real catalogue would not be supportable.

### Query autocomplete

Out of scope by design; it is named in the README. See the brief.

## Writing rules (standing, for every output)

- **No claim about Amazon's internals.** Nothing here reconstructs or describes Amazon's search. If a sentence could
  be read that way, stop and flag it.
- **Catalogue size.** Any figure for the size of Amazon's catalogue must either be cited to a named third-party
  tracker, with its date and method, or be written as "hundreds of millions by third-party estimates". There is no
  official number.
- **Corpus size.** The TREC corpus is 1,118,658 products, not 1.8M (Stage 1). The 1.8M figure matches ESCI's
  all-locale product count (1,802,772); 1,661,907 is the top of the TREC id space across locales.

## Stage 1: data and licences (2026-12-08)

All counts are in `results/stage1_counts.json` and `logs/stage1_verify.out`; licences are in `docs/legal.md`.

### Matches its source

- **WANDS:** 42,994 products, 480 queries, 233,448 judgments, exactly as stated.
- **AmazonQAC:**
  - test: 20,000 rows and 16,667 unique terms (stated 20k and 16.7K);
  - train: 395,550,004 rows, read from the parquet footers (stated 395M; the brief says 395.6M).
- **ESCI:** 130,652 queries and 97,345 US queries, as stated.
  - Rows are a few hundred below the paper's Table 1, and the paper itself gives three different totals.
  - Median 16 judgments per US query.
  - 482,105 is the number of US products in the small version (Task 1).

### Corrections to the brief

1. **ESCI licence.** It is Apache-2.0 (repo README and LICENSE), not CC-BY-NC-SA.
2. **TREC corpus size.** It is 1,118,658 products (US), not 1.8M.
   - 1,661,907 is the top of the TREC id space across locales.
   - 1.8M matches ESCI's all-locale product count (1,802,772).
   - The two corpus files hold the same docids. All 340 judgments that fall outside the corpus are grade 0 or −1.
3. **TREC 2023 queries are synthetic.** The overview says they came from GPT-4 prompts and sub-spans of product titles.
   157 of the 926 are bare ASINs, and none of those was judged.
4. **2023 topic count.** The qrels cover 186 topics, while the paper evaluates 182; the gap is unexplained so far.
   The paper also contradicts itself on runs: 62 runs in total, with "39" in one place and "49" in another for how
   many were baselines. Every one of the 186 topics has a grade ≥ 1 judgment; 8 have no grade ≥ 2.
5. **0.4763 is a fine-tuned run.** It is `simple-trec-product-search-all-miniLM-L12-v2` ("Zero Shot: N"). The
   zero-shot all-MiniLM-L12-v2 on the simple collection scored 0.5288. Stage 5 must name which one it reproduces.
6. **No CatA/CatB in either year's TREC material.** 2023 has one task, end-to-end ranking with up to 100 products per
   query. The 2024 run list includes rerank-a-top-100 and rerank-a-top-1000 runs, but no official split. Stage 3 has
   to define the task split itself and say so.
7. **Data defect.** In `corpus.jsonl.gz` (the "metadata" corpus) the text field is letter-spaced ("P r o d u c t").
   The simple corpus is clean. We use the simple corpus.
8. **Home Depot.** Home Depot (Kaggle) search terms were used privately for a Stage 2 side check and are excluded from this project because the competition's data-use rules could not be confirmed.

## Stage 2: query representativeness (2026-12-08)

Rules: `criteria/stage2_criteria.md` (sha256 71bd65e5…, then amendment 1 before any result, 565bd2f4…).
Output: `results/stage2_queries.json`. Reference R-test: 20,000 AmazonQAC test searches. R-train sample: 39,564,859
searches, 13,373,077 distinct terms; popularity is constant within a term.

**Gate under the rules as written: PROCEED.** No primary set is CLOSE. After amendment 2, CLOSE means 2 or fewer
of 7 dimensions differ materially.

| Set | Material dimensions | Effects, correlated pairs collapsed |
|---|---|---|
| TREC23-judged | 7 of 7 | length, brand, model number, attribute, popularity |
| TREC24-judged | 4 of 7 | length, popularity |
| ESCI-small | 4 of 7 | length, popularity |
| WANDS | 4 of 7 | brand (lexicon-biased), attribute, popularity |

The reference is stable. The R-train search-weighted draw is within TVD 0.03 of R-test on length and within 1.2 pp on
every share. Its head and exact-overlap figures are artefacts, because those terms are looked up in their own sample.

### Headline (owner's framing, revised 2026-12-08 after the weighting-unit check)

**AmazonQAC is the only real-demand reference in this project.** Both TREC years have LLM-generated queries (2023:
GPT-4 and title spans, per the 2023 overview; 2024: per the 2024 guidelines and the 2025 overview). So TREC cannot
stand in for what real queries look like in either year.

**Apart from TREC 2023, the benchmarks are broadly similar to real queries in form.** ESCI-small and TREC24 do not
differ materially on brand, model number or attribute (ESCI-small within 4 pp; TREC24's attribute gap is −6.3 pp, but
its CI [−12.7, +1.1] includes 0, so it is not material). They do differ materially on length (median 4 words against
3). WANDS matches on length but differs on attribute (+8.5 pp) and brand (lexicon-biased). **What differs most is
weighting.**
*Corrected 2026-12-12: this paragraph previously said TREC24 and ESCI-small were "within 5 pp" on all three shares,
which is wrong for TREC24's attribute share, and did not say that both differ materially on length.*

- A benchmark lists each query once, and its score is an unweighted mean over queries. Real demand counts every
  search.
- Head searches (popularity ≥ 1,000) are 15.6% of real searches, but only 0.2% of distinct real search terms (R-unique).
- The benchmarks sit in between:

| Set | Head share | Head weight, relative to traffic |
|---|---|---|
| WANDS | 6.7% | 2.3× less |
| TREC24 | 3.8% | 4.1× less |
| ESCI-small | 2.5% | 6.2× less |

- So the benchmarks include **more** popular queries than a uniform draw of real distinct queries would, by roughly
  12 to 33 times. But because every query counts once, an unweighted benchmark mean gives the popular head 2 to 6
  times less weight than traffic does.
- **Practical consequence (a hypothesis for Stage 10, not yet measured).** A system chosen on these benchmarks is
  chosen mostly on tail behaviour.
- **What is wrong, and was briefly in this file.** "Benchmarks under-sample or under-represent popular searches" is
  wrong as a sampling claim; it is a weighting effect. The owner's draft "three to six fold" is replaced by the
  measured 2.3 to 6.2. "The queries that carry most of the traffic" is also wrong: the head is 15.6% of searches.
- **TREC 2023** is the exception in form as well: 7 of 7 dimensions differ, median 8 words against 3.
- **Length** is a second effect for ESCI-small and TREC24: median 4 words against 3.

### Caveats to carry

- **Head share mixes popularity with time drift.** The lookup is exact-string against September 2023. ESCI was
  published in 2022 (its collection dates are not stated) and the TREC queries come from 2023–24 (both years synthetic: LLM-generated per the 2024
  guidelines and the 2025 overview). Older queries name older products, so they miss exact matches without necessarily
  being rare. Even the October R-test is 41.5% unseen. These data cannot separate "under-weights popular searches"
  from "older".
- **WANDS brand share is undercounted.** The brand lexicon comes from the ESCI (Amazon) catalogue, so WANDS's −8.7 pp
  brand figure is not interpretable as a property of WANDS.
- **The gate counted correlated pairs separately** (words and characters; head and exact overlap). This is POST-HOC.
  The verdict is PROCEED either way, because TREC23 differs on 5 of 5 merged effects.
- **Misspelling was attempted and discarded (amendment 2, post-hoc).** The rule flagged a query as misspelt if a
  token was close to a much more frequent real-search token. A hand check of 30 flagged queries per set, read by eye,
  found roughly 18 of 30 correct for ESCI-small, 7 of 24 for WANDS and 2 of 12 for TREC23. The dictionary lacks
  inflected forms ("played", "knobs"), and brand names are missing. A measure that is wrong about half the time is
  not reported. Its numbers are removed from `results/stage2_queries.json`; the superseded output is kept locally,
  gitignored, in `data/derived/superseded/`.

### What we got wrong (seeds for the README section)

- **The model-number rule contradicted itself.** A unit test caught it before any result: the unit exclusion matched
  bare numbers. Recorded as amendment 1.
- **The misspelling rule rests on a dictionary without inflections.** Precision is low, and this should have been
  spot-checked before the rules were frozen.
- **The gate counted correlated dimensions as independent,** which makes "differs on 4 of 8" look broader than two
  effects.

#### The owner's errors, recorded at the owner's instruction (2026-12-08), with their source

- **ESCI licence.** The brief said CC-BY-NC-SA; the repository says Apache-2.0.
- **1.8M products.** The TREC corpus is 1,118,658 US products. ESCI's count across all locales is 1,802,772, and the
  TREC 2025 overview (trec.nist.gov/pubs/trec34/papers/Overview_product.pdf, section 2) says "the collection features
  1,803,063 products" for the 2023–24 collection. The released corpus does not match that.
- **The 0.4763 target.** That run is a fine-tuned MiniLM (`simple-trec-product-search-all-miniLM-L12-v2`). The
  off-the-shelf all-MiniLM-L12-v2 scored 0.5288.
- **The CatA/CatB split** (now recorded as a finding about the track's documentation; see "Documentation
  discrepancy" below). It was asserted from the 2025 overview, which says of the 2023–24 setup: "In
  CatA runs, retrieval is from the full corpus while in CatB, retrieval is on a provided top 1000 BM25 retrieved subset
  for reranking." The 2023 overview describes one task ("The product search track has one task: product ranking").
  The 2024 guidelines (trec-product-search.github.io/2024.html) also describe one task, end-to-end retrieval, with
  reranking a provided BM25 top 1000 as one of three permitted approaches. Each year has a single qrels set, so there
  is no separately evaluated category. The overview describing the earlier years is inconsistent with their own
  documents.

- **"Densely judged, holes minimal" (WANDS).** Measured Hole@10 is 19.1% (BM25) and 17.2% (dense). The adopted
  wording is "even-handed but about 20% unjudged".

#### Claude's errors

- **"Neither year has CatA/CatB" was too strong for 2024.** 2024 offered a provided BM25 top-1000 for reranking, as
  a permitted approach within one task. Corrected above.
- **"How the 2024 queries were made is not yet known" was wrong by omission.** The 2024 guidelines say the focus was
  "generating sythetic queries via simulation and leveraging large language models", and the 2025 overview says "We
  used LLMs to generate queries that constitute the test collection." The TREC 2024 queries are synthetic too.
  - It is still worth recording that TREC24 was close to real demand on brand, model number and attribute (Stage 2).
    Synthetic generation does not by itself make queries unlike real ones.
  - Exactly how they were generated is not described in anything found so far.
- **The Stage 2 head-share headline was passed through without checking the weighting unit** (benchmarks count each
  query once; the reference counts searches). Corrected in the Stage 2 headline.

#### Also wrong

- **The misspelling measure** was frozen without a precision check and failed one afterwards. It was discarded
  (amendment 2).

## Restructure for Stage 4 (owner's decision, 2026-12-08); goes into the pre-registration

- **WANDS is the primary, well-judged collection.**
  - 480 queries, 233,448 judgments, MIT licence.
  - The closest to real demand on length.
  - It shows what the answer looks like when the benchmark is good.
  - Its brand share is undercounted (Amazon-derived lexicon).
- **Raw ESCI is the sparsely judged regime.** Median 16 judged products per query. It shows what the answer becomes
  when judging is sparse.
- **TREC 2023 is a case study, not a measurement.** It documents both failure modes at once: synthetic queries
  (GPT-4 and title spans) and a narrow pool (mostly the organisers' own baselines, 4 groups).
- **TREC 2024 is a secondary check.** Its 80 judged topics are stated every time it appears. Its queries are also
  synthetic (LLM-generated), and that is stated with it.
- **The core result is unchanged.** The same systems are scored against dense judgments and against sparse ones,
  asking whether the conclusion changes.
- **182 against 186 (TREC 2023).** Resolved in Stage 5 by matching published scores. If matching does not explain it,
  the write-up says so, and neither number is picked to fit.

## Published BM25 on ESCI: what each number measures (Stage 3 input, sources read 2026-12-08)

The spread is explained by three things: the task (rerank the judged list, or retrieve from the catalogue), the depth
(full list or @10), and which queries were used.

| Value | Source | Task | Metric | Queries |
|---|---|---|---|---|
| 0.081 | OpenSearch blog "semantic-science-benchmarks" (dated 2023-03-30 in the page metadata; last updated 2025-06-18) | retrieval over the 482,105-product corpus (inferred from its corpus table: 482,105 "passages"; the page does not say "full corpus") | nDCG@10, gains E 100 / S 10 / C 1 / I 0 | 8,956 US test |
| 0.539 | Margaris et al., Electronics (MDPI) 15(23):5443 | BM25 over 20,140 pooled products, then ranked | nDCG@10 | 1,000 US sample |
| 0.675 | Reddy et al. 2022, arXiv:2206.06588, Table 4 (English column; Terrier BM25, title) | Task 1 rerank of the judged list | nDCG (full list) | public test, English |
| 0.6942 | ShopRank README (GitHub jasirjru/shoprank; not peer-reviewed) | Task 1 rerank, title | nDCG@10 | 8,956 US small test |
| 0.707 | Margaris et al. (as above); random ordering scores 0.583 | Task 1 rerank | nDCG@10 | 1,000 US sample |
| 0.8202 | ShopRank README | Task 1 rerank, title | nDCG (full list), gains 1 / 0.1 / 0.01 | 8,956 US small test |

- The ESCI paper's own text gives BM25 "0.551", against 0.563 in its Table 4 (overall). It is internally inconsistent.
- ShopRank notes that Amazon's released evaluation code swaps the S and C gains (S 0.01, C 0.1).
- **The brief's "about 0.32 to 0.82":** 0.82 is found (ShopRank, full-list rerank). **0.32 is not found** in any
  source read so far. The sourced range is 0.081 to 0.82.

## BEIR Hole@10, checked against the paper (2026-12-08)

BEIR (Thakur et al. 2021, arXiv:2104.08663v4, Table 4) reports Hole@10 on **TREC-COVID**:

| System | Hole@10 |
|---|---|
| BM25 | 6.4% |
| docT5query | 2.8% |
| ANCE | 14.4% |
| DPR | 30.6% |
| TAS-B | 31.8% |

The paper's wording on the cause is an inference: the low lexical figures are "indicating that the annotation pool
contained the top-hits from lexical retrieval systems". The brief said "because pools were built from lexical systems".
Write it as BEIR's inference, on one collection.

## Stage 3: holes and task definitions (2026-12-08)

- Rules: `criteria/stage3_criteria.md` (sha256 ad352f49…), plus clarification 1, made before any TREC result
  (84ecbe14…): the 38,487 TREC products with empty text are excluded from both systems.
- Results: `results/stage3_holes.json` and `results/stage3_task_definitions.json`.
- Systems:
  - BM25: Pyserini 2.5.0, k1 0.9, b 0.4, title + description.
  - Dense: all-MiniLM-L12-v2, off-the-shelf, exact cosine.
  - The MPS encodings match CPU to 8e-7 on every collection.
- Build times: dense encoding took 80 s (WANDS), 842 s (ESCI) and 2,503 s (TREC). BM25 indexing took 4 to 10 s.

### Hole@10 (share of top-10 with no judgment; 95% CI)

| Collection | Queries | BM25 | Dense | Dense − BM25 |
|---|---|---|---|---|
| WANDS | 480 | 19.1% [16.6, 21.7] | 17.2% [14.8, 19.6] | −1.9 pp [−4.0, +0.2] |
| ESCI-small (catalogue 482,105) | 8,956 | 66.5% [65.9, 67.1] | 70.9% [70.4, 71.5] | +4.4 pp [+3.9, +5.0] |
| TREC23 | 186 | 0.4% [0.1, 0.8] | 4.6% [3.0, 6.4] | +4.2 pp [+2.6, +6.0] |
| TREC24 | 80 | 0.0% | 13.1% [9.1, 17.4] | +13.1 pp [+9.1, +17.4] |

*Convention (owner, 2026-12-11): Hole@10 = unjudged in the top 10 ÷ 10 everywhere, so slots a system leaves empty are not counted as holes. Stage 3 originally divided by the number returned, which only changes BM25 on WANDS (19.3%) and ESCI (67.2%). `results/stage3_holes.json` keeps the original computation.*

- **WANDS is not hole-free, but its holes are symmetric.** About one in five top-10 results is unjudged. The holes
  are concentrated: 249 of 480 queries have none under BM25, and 16 have all 10 unjudged. The dense − BM25
  difference is −1.9 pp [−4.0, +0.2], so the two are not distinguishable.
  - **Wording adopted (owner, 2026-12-08): "even-handed but about 20% unjudged".** The owner's earlier "densely
    judged, holes minimal" was wrong (see "what we got wrong"). Even-handedness is the property that matters, and it is
    what sets WANDS apart: dense has no detectably different hole rate from BM25 on WANDS, and more on ESCI, TREC23
    and TREC24.
- **ESCI's judgments miss about two-thirds of what either system retrieves from the catalogue.** Dense misses
  4.4 pp more.
- **TREC shows what a pool does for systems that were in it.**
  - Our BM25 is close to the BM25 baselines in both years' pools: 0.4% and 0.0% holes.
  - Our off-the-shelf MiniLM-L12 is close to the 2023 MiniLM baselines, which were in the pool: 4.6% holes.
  - 2024's pool (from the run list) had BM25, TAS-B, SPLADE, GTE and Snowflake but no MiniLM: 13.1% holes.
  - BEIR's TREC-COVID pattern (lexical about 6%, dense 14–32%) shows up here as "in the pool against not in the
    pool". These are observations from run lists, not a controlled test.

### Task definitions on ESCI-small test (8,956 queries; no query excluded)

| Definition | Gains | Random floor | BM25 | Dense |
|---|---|---|---|---|
| R-full (rerank the judged list, full nDCG) | paper | 0.7466 | 0.8198 [0.8165, 0.8230] | 0.8293 [0.8262, 0.8323] |
| R-10 (rerank the judged list, nDCG@10) | paper | 0.5776 | 0.6949 [0.6906, 0.6993] | 0.7105 [0.7062, 0.7146] |
| C-10 (catalogue retrieval, nDCG@10) | paper | < 0.0001 | 0.2956 [0.2898, 0.3016] | 0.2710 [0.2654, 0.2765] |
| R-full | code (S↔C) | 0.7141 | 0.7985 | 0.8062 |
| R-10 | code | 0.5422 | 0.6729 | 0.6854 |
| C-10 | code | < 0.0001 | 0.2948 | 0.2677 |

- **Headline: published rerank nDCG on this benchmark is mostly floor.** Randomly ordering each query's judged list
  scores 0.747 (full-list nDCG). The widely quoted BM25 figure of about 0.82 is 0.07 above that, so about 91% of it is
  floor. At @10 the floor is 0.578.
  - This applies to the rerank definitions only. Catalogue-retrieval figures (0.081, 0.296, 0.3196) have a floor
    below 0.0001.
- **Where each published number sits:**
  - ShopRank's 0.8202 (full) and 0.6942 (@10) match our R-full 0.8198 and R-10 0.6949, even though they used title
    only and we used title + description. This is a consistency check, not a reproduction.
  - MDPI's 0.707 at @10, with random 0.583, is R-10 on a 1,000-query sample.
  - The ESCI paper's 0.675 (English, Terrier) is R-full on a different test sample.
- **The brief's 0.32 is now sourced:** github.com/rasagyavatsal/product-search-amazon-esci (HEAD a8a74430c1,
  2026-10-22) reports BM25 nDCG@10 0.3196 for "Full-catalog retrieval", 482,105 products, all 8,956 US test queries,
  official gains. That is C-10.
  - Our C-10 BM25 is 0.2956, a gap of 0.024. Their setup differs: `bm25s` with k1 1.2, b 0.75, indexed on title +
    brand + colour; ours is Lucene, k1 0.9, b 0.4, title + description. Untested which difference accounts for the gap.
  - Their dense (all-MiniLM-L6-v2) is 0.2633 against our L12's 0.2710, and BM25 beats dense in both projects.
  - Their README says "Comparing methods against each other is still fair". Our Hole@10 says otherwise: dense leaves
    4.4 pp more of its top 10 unjudged.
- **Unresolved:** the OpenSearch 0.081, against 0.296 and 0.3196 for the same task. Its protocol is not stated fully
  enough to tell why.
- **The winner depends on the definition (descriptive; no paired test was pre-registered).** Under both rerank
  definitions dense is above BM25, with non-overlapping CIs. Under C-10 BM25 is above dense, also non-overlapping.
  - C-10 is the definition where unjudged results count as non-relevant, and dense has more of them (+4.4 pp holes).
  - This is the Stage 8 question in miniature. It is noted here as an observation only; Stage 8 tests it under
    pre-registered rules.

## Finding: documentation discrepancy in the TREC Product Search track (2026-12-08)

Anyone building on these collections will hit this. The sources disagree on the corpus and the task structure.

| | TREC 2023 overview (arXiv:2311.07861v2) | 2024 guidelines (trec-product-search.github.io/2024.html) | TREC 2025 overview (trec.nist.gov/pubs/trec34/papers/Overview_product.pdf), describing 2023–24 | Released data (Stage 1) |
|---|---|---|---|---|
| Tasks | "The product search track has one task: product ranking." | "The product search track one task, end to end retrieval." Reranking a provided BM25 top 1000 is one of three permitted approaches. | "In CatA runs, retrieval is from the full corpus while in CatB, retrieval is on a provided top 1000 BM25 retrieved subset for reranking." | one qrels set per year |
| Corpus | "Collection 1,661,907" (Table 1) | (not stated) | "the collection features 1,803,063 products"; "The 1.8 million products from the ESCI Datasets" | 1,118,658 products (US); 38,487 of them with empty text; id space up to 1,661,907 |

## Pool membership and holes: the same model across the two TREC years (2026-12-08)

**Observation.** Off-the-shelf all-MiniLM-L12-v2 has Hole@10 of:
- **4.6%** [3.0, 6.4] on TREC 2023, whose pool included MiniLM baselines (zero-shot and fine-tuned, L6 and L12;
  2023 overview, Table 3);
- **13.1%** [9.1, 17.4] on TREC 2024, whose pool (2024 appendix run list) included no MiniLM run.

That is a rise of 2.8× (+8.5 pp [+4.2, +13.1]; unpaired bootstrap, computed descriptively after the fact). Our BM25 is
near 0 in both years (0.4% and 0.0%), and both pools included BM25 runs.

**What this adds to BEIR.** BEIR (arXiv:2104.08663v4, Table 4, TREC-COVID) reports BM25 at 6.4% and dense systems
at 14.4–31.8%, and infers the cause ("indicating that the annotation pool contained the top-hits from lexical
retrieval systems"). In BEIR the system type and pool membership move together. Here the system is held fixed and
its pool membership changes. BEIR inferred the mechanism; this measures it, with the system held constant.

**What it does not yet control: the year.** Pool membership is not the only thing that changed between 2023 and
2024:
- the queries differ (both LLM-generated, by different procedures);
- judging depth differs (median 608 against 382 judged products per topic);
- the pools differ in other systems;
- the 2023 MiniLM runs used the track's own text preparation, not ours.

BM25 near 0 in both years shows that judging depth did not leave pooled systems uncovered. It does not rule out
shallower 2024 judging as the reason a non-pooled system shows more holes. **Stage 4 therefore pre-registers a
crossover:** TAS-B was pooled in 2024 (Lowes-DS run) and not in 2023. If pool membership drives holes, TAS-B should
show the opposite pattern to MiniLM: more holes in 2023 and fewer in 2024. A model in neither pool is the second
control. The section's claim stays at "measured with the system held fixed; year not yet controlled" until that
result exists.

## Stage 5: harness gate (2026-12-08 to 2026-12-09): STOP, then continued by post-hoc Amendment 1

Criteria: `criteria/stage5_criteria.md`, sha256 16411ba53f389eea1168f5d181229761cb69fb74c0f0c625eaae6327bf919b15,
hashed 11:14:07Z, before the collection was downloaded and before any run. The gate rules are copied verbatim from
PREREGISTRATION.md section 7; the criteria file adds operational detail only.

**Collection.** `data/pyserini-simple/collection.jsonl.gz` from the track's HF corpus repository, sha256 d7f46d94…
(matching the repository's LFS listing). It holds 1,118,658 documents; none has empty `contents`.
- **Observation:** each `contents` value is a JSON-serialised string, `{"title": "...", "text": "..."}`. The track's
  BM25 index therefore contains the literal tokens "title" and "text" in every document. We indexed it as-is, because
  the target is the track's own run on this file.
- Unlike Stage 3, no document is excluded for empty text here, because the JSON wrapper is never empty.

**BM25: PASS.**
- Setup: Pyserini 2.5.0 defaults (JsonCollection, default analyzer, BM25 k1 0.9, b 0.4), top 100, TREC 2023 queries,
  all 186 judged topics, trec_eval 9.0.7 `-c -m ndcg_cut.10`.
- Result: nDCG@10 **0.6556**, against the target 0.6540 (`BM25-pyserini-simple-collection`, 2023 overview Table 3).
- Δ is +0.0016, within the 0.005 tolerance.
- 95% CI [0.615, 0.695], for context only; it does not enter the gate.
- Every topic returned results, so `-c` makes no difference.
- Index: 58 s. A second pass reproduced the run byte for byte.
- `results/stage5_gate.json`.

**Dense: MISS.** Run resumed 2026-12-09T04:52:40Z after the owner's overnight pause, with no change to the encoding
settings. The criteria hash was rechecked first (16411ba5…, unchanged).
- Setup: all-MiniLM-L12-v2 (revision a50ef00143), the model's defaults (mean pooling, max_seq_length 128,
  normalised), on the collection's `contents` field. All 1,118,658 documents were encoded fresh; none was reused
  from Stage 3, because no `contents` string matches Stage 3 text byte for byte.
- Encode: 2,735 s on MPS, against the 43–50 min estimate. The MPS-against-CPU check passed (max |Δ| 6e-7).
- Result: nDCG@10 **0.6137** against the target 0.5288 (`simple-all-MiniLM-L12-v2-zero-shot`, 2023 overview Table 3).
- Δ is **+0.0849**, outside the 0.02 tolerance. 95% CI [0.572, 0.654], for context only.
- The miss is upward: our zero-shot MiniLM scores 0.085 *above* the published figure. It also scores above the
  track's metadata-collection version of the same model (0.5660, Table 5). It is 0.04 below our BM25.
- BM25 was re-scored in the same run: 0.6556, from a run file byte-identical to last night's. The qrels, topics and
  trec_eval path are therefore the same ones that reproduce the published BM25 to 0.0016.

**182 against 186: does not explain it.**
- **No documented rule.** The 2023 overview says "182 evaluated queries" and "the mean score across the 182 queries
  that NIST assessed", but states no rule for which 4 topics drop out. The other sources say nothing:
  - NIST's `product2023.html` carries only links.
  - The track's HF 2023 query and qrels repositories have no dataset card.
  - The track site's 2023 data table lists the test queries as 186.
- **No subset could explain it either.** This is a bound over every 182-topic subset, not a chosen subset:
  - Dropping the 4 highest-scoring topics gives 0.6052, the lowest any 182-topic mean can be. That is still 0.076
    above the target.
  - The full range is 0.6052 to 0.6272. Every 182-topic set misses.
- The NIST and HF qrels files hold identical (topic, docid, grade) triples; they differ only in delimiters.

**Gate verdict: STOP.** Section 7 of the pre-registration: "A miss beyond tolerance that cannot be explained stops
the project at Stage 5."
- The dense miss is beyond tolerance.
- The only explanation the criteria admit (a documented 182-topic rule) does not exist and could not close the gap.
- The project stops here. Stage 6 is not started.
- Recorded in `results/stage5_gate.json` (`gate.verdict`).
- The stopped run of 2026-12-08 is kept as `logs/stage5_gate_stopped.{json,out}`. The full run's log is
  `logs/stage5_gate.{json,out}`.

**Candidate explanations: listed, not tested, and none can lift the stop.** The owner instructed that no variant be
run before reporting.
1. **Text given to the encoder.** We encoded the JSON-wrapped `contents` (`{"title": ..., "text": ...}`). The track
   may have encoded something else, such as plain title + text or title only. This is undocumented.
2. **Encoder settings.** The track site's only dense example is Tevatron (`--q_max_len 32`, otherwise Tevatron
   defaults). Tevatron's defaults differ from sentence-transformers' (pooling and passage length among them). If the
   zero-shot baseline went through Tevatron, its embeddings are not the model's sentence-transformers embeddings.
   This is undocumented for the zero-shot runs.
3. **Retrieval depth or index type.** The track may have used an approximate index, or a different cut-off before
   scoring. This is undocumented.
4. **A labelling error in Table 3** (for example, run names swapped between the simple and metadata variants). This
   is not checkable from the paper. Neither Table 5 value (0.5288 simple, 0.5660 metadata) is near ours.

None of these is a documented rule, and the criteria say no explanation found after the result lifts the stop.
Whether to amend the pre-registration, and on what terms, is the owner's decision. Any amendment would be post-hoc
and labelled so.

**What the stop does and does not say.**
- It says the harness cannot reproduce the published zero-shot dense baseline under its documented settings.
- It does not say our dense number is wrong. It is the model's default behaviour, checked on MPS against CPU.
- The BM25 half of the harness reproduces.

### After the STOP (2026-12-09): checks, Amendment 1, diagnostic

**Step 1: upward-bias checks on the existing dense run (no new encoding). All clean.**
- **Coverage:** retrieval was over the full collection. The dense matrix has 1,118,658 rows (unique ids), and the BM25
  index has 1,118,658 documents. Every topic has exactly 100 results.
- **Unjudged documents retrieved:** 7,803 of the 18,326 distinct docids the dense run returns appear in no qrels entry.
  On average, 44.5% of each topic's top 100 is unjudged for that topic.
- **Hole@10:** 11.4% on 186 topics (112 topics with no hole). This is far from 0%, so the run was not confined to
  judged products. It is higher than Stage 3 MiniLM on our own text (4.6%).
- **BM25 on the same collection:** Hole@10 is 0.0% on all 186 topics. This is consistent with the track's own run
  on this file being in the pool.
- **Code path:** the dense section of `scripts/stage5_gate.py` (lines 119–174) reads no qrels, topic filter or
  judged-document list. The qrels are read in two places only:
  - line 81, where `data.trec` selects the 186 judged topic ids (the evaluation set);
  - line 54, in scoring.
  The candidate set is every document with non-empty `contents`, which is all of them.
- **Per topic, dense minus BM25 nDCG@10:** mean −0.042, median −0.010. Dense wins 70 topics, ties 17 and loses 99.

**Amendment 1 (POST-HOC).** It was appended to PREREGISTRATION.md, with no existing text edited (39 lines added, 0
removed).
- Hashed 2026-12-09T06:25:52Z:
  sha256 cd6c979055edb0f4f87268da656fdcb46d3c329131e0d550bc642c46de6adca8.
- The original pre-registration (273da7e6…, tag `prereg-v1`) is unchanged above it.
- **The amendment fixes, before the diagnostic ran:**
  - one diagnostic: MiniLM on plain title + " " + text, parsed out of the JSON wrapper;
  - its interpretation: within 0.02 of 0.5288 means "gap explained by input format"; otherwise "gap unexplained";
  - a decision independent of the result: continue to Stage 6, report the dense non-reproduction as a finding and a
    limitation, and describe the harness as validated on BM25 only.
- Amendment 1 was hashed locally before the diagnostic but pushed after it (GitHub time 2026-12-09T07:53:45Z). Its
  pre-result status rests on the local hash log only.
- **This amendment is a post-hoc change to a gate.** The STOP verdict stays recorded in `results/stage5_gate.json`,
  with the amendment referenced beside it.

**Diagnostic: gap unexplained.**
- Setup:
  - all 1,118,658 JSON wrappers parse, each with exactly the keys title and text;
  - 38,487 parse to empty text and are excluded (the same count as Stage 3);
  - 1,080,171 documents encoded, model defaults, revision a50ef00143.
- Encode: 2,529.6 s on MPS. The MPS-against-CPU check passed (max |Δ| 5e-7).
- Result: nDCG@10 **0.6448**, Δ **+0.1160** against 0.5288. 95% CI [0.604, 0.683], for context only.
- Hole@10 is 4.8%. Run: `runs/stage5/trec23-dense-plaintext.run`.
- **Interpretation, as fixed by the amendment: "gap unexplained".** Plain text moves the score *further* from the
  published figure, not toward it. The JSON wrapper costs about 0.03 nDCG@10 (0.6137 against 0.6448); it does not
  account for the gap.
- **Consistency check** (scoring an existing artefact, no new run): Stage 3's dense run on TREC 2023, from our own
  title + description text, scores 0.6485.
  - 1,074,936 of the 1,080,171 texts are byte-identical between the two; 5,235 differ.
  - 123 of 18,600 run positions differ.
  - Two independent encodes of essentially the same text agree near 0.645.

**What the write-up says (per the amendment).**
- Off-the-shelf all-MiniLM-L12-v2 scores 0.61–0.65 nDCG@10 on TREC 2023 under its default settings, against a
  published 0.5288.
- We could not reproduce the published zero-shot dense baseline, and the gap is unexplained.
- The harness is validated on BM25 only: 0.6556 against 0.6540. Dense is checked internally:
  - MPS and CPU agree;
  - retrieval covers the full collection;
  - no judged-document restriction;
  - the plain-text and JSON inputs both sit far above the target.
- This is a finding about the reproducibility of a published baseline. It says nothing about any company's
  production system.

### What we got wrong (Stage 5)

- **Claude:** the first run script went straight from BM25 into dense encoding. To honour the pause it had to be
  stopped by a signal between the two steps, rather than run in a BM25-only mode from the start. No output was
  half-written. The `--bm25-only` mode was added afterwards and produced a byte-identical BM25 run.
- **Claude:** the criteria fixed the dense text as the JSON-wrapped `contents` without first confirming what the
  track encoded for its dense baselines. That was the only text both systems could share without a further choice,
  and the organisers do not document theirs. Fixing it before the result was right; not flagging it in the criteria
  as the largest undocumented risk to the dense target was a miss.
- **Pre-registration:** the dense tolerance (0.02) assumed the published zero-shot figure was reproducible from the
  model's defaults. It was not, and the pre-registration had no fallback for an undocumented-settings miss. That is
  why the gate stops rather than degrades.
- **Owner and Claude:** the gate stopped, and the project continued by a post-hoc amendment. That is recorded as a
  post-hoc change, not as a pass. The STOP remains the gate's verdict.

## Stage 6: dense runs D1–D3, run files and Hole@10 only (2026-12-09)

Criteria: `criteria/stage6_criteria.md`, sha256 f2c9685c89db7db198a748c8239789e4c53f3c2dca999b5b195c0bbce727762a,
hashed 09:07:13Z, before any encoding. It copies PREREGISTRATION.md sections 3 and 4 verbatim.

**Ordering rule.** Section 3 says α is chosen before any test-fold or ESCI hybrid result. So in Stage 6:
- no nDCG was computed on any collection or definition (trec_eval was not called);
- no metric of any kind was computed on the WANDS test fold;
- no hybrid was built, α was not tuned, and no hypothesis was tested;
- no difference between systems or years was computed.
Scoring waits for Stage 7, after α is fixed.

**D1: Stage 3 embeddings reused on all three collections.** Every condition in criteria section 5 held:
- **Revision.** The only cached snapshot is a50ef00143, first downloaded during the Stage 3 build.
- **Settings.** max_seq_length 128 and normalised.
- **Text.** Same loaders and the same docids in the same order.
- **Empirical check.** 500 documents per collection were re-encoded on CPU with the pinned revision. The maximum
  absolute difference from the stored vectors was 2.7e-7 (WANDS), 3.1e-7 (ESCI) and 3.3e-7 (TREC), and norms were
  within 1.2e-7 of 1.
- **Values.** D1 Hole@10 equals the Stage 3 figures exactly (ESCI 70.9%, TREC 2023 4.6%, TREC 2024 13.1%).

**D2 and D3.** Loaded at their full revisions:
- D2: TAS-B, b12d9352e776…, CLS pooling, 768 dimensions, unnormalised dot product.
- D3: b207367332…, mean pooling plus a Normalize module, 384 dimensions.
- Both at max_seq_length 128 (asserted). For TAS-B this is the pre-registered deviation from its default of 512.
- Encoded in 20,000-document chunks saved atomically, under `nice -n 10`, in the order WANDS, ESCI, TREC. Nothing
  crashed, so no resume was needed.
- MPS-against-CPU agreement:
  - D1 and D3: maximum score difference at most 8e-7.
  - D2: at most 1.4e-4 on unnormalised scores of order 100.

**Outputs.**
- 18 run files in `runs/stage6/`: C-10 runs for WANDS (all 480 queries), ESCI, TREC 2023 and TREC 2024 for each
  Dk, plus rerank runs (serving R-full and R-10) for WANDS and ESCI.
- TREC rerank runs were not written. No section 6 test uses them, and TREC judged lists include products with no text.
- `results/stage6_holes.json` and `results/stage6_cost.json`.

### Hole@10 (share of the top 10 with no judgment; 95% percentile bootstrap CI over queries)

*Convention (owner, 2026-12-11): ÷ 10 everywhere. Every Stage 6 run returns 100 results, so no figure below changes.*

| Collection (n) | D1 all-MiniLM-L12-v2 | D2 TAS-B | D3 multi-qa-MiniLM-L6 |
|---|---|---|---|
| ESCI-small test (8,956) | 70.9% [70.4, 71.5] | 70.1% [69.6, 70.7] | 72.7% [72.1, 73.2] |
| TREC 2023 (186) | 4.6% [3.0, 6.4] | 8.0% [5.9, 10.5] | 7.4% [5.3, 9.6] |
| TREC 2024 (**80 topics, LLM-generated queries**) | 13.1% [9.1, 17.4] | 1.5% [0.6, 2.5] | 12.3% [8.8, 16.1] |
| WANDS tuning fold (120) | 13.4% [9.2, 18.0] | 15.4% [10.8, 20.4] | 14.7% [10.2, 19.4] |

Context from Stage 3, for L1 (BM25): ESCI 66.5%, TREC 2023 0.4%, TREC 2024 0.0% (÷ 10 convention). L1's WANDS
figure (19.1%) covers
all 480 queries, so it is not on the tuning fold and is not comparable here.

**Integrity note: these values bear on H5a and H5b, and they are now seen.**
- The owner's Stage 6 instruction required Hole@10 on TREC 2023 and 2024 for every Dk. Those are the quantities
  H5a (D2 2023 against 2024) and H5b (D3 against D1 on 2023) test.
- No difference, CI on a difference, or test was computed. Stage 8 will run H5a and H5b exactly as pre-registered.
- But the direction of both is now visible in the table above:
  - D2 shows the mirror pattern of D1 (pooled in 2024 only, it has the higher hole rate in 2023);
  - D3 sits above D1 on TREC 2023.
- So H5a and H5b can no longer be described as blind when they are tested. The write-up must say so.
- The pre-registered test, threshold and Holm correction are unchanged.

### Cost record (for Stage 11; not latency)

| Collection | System | Docs | Dim | Matrix size | Encode | Query encode + search |
|---|---|---|---|---|---|---|
| WANDS | D1 | 42,994 | 384 | 0.07 GB | 80 s (Stage 3) | 1.8 s |
| WANDS | D2 | 42,994 | 768 | 0.13 GB | 206 s | 0.4 s |
| WANDS | D3 | 42,994 | 384 | 0.07 GB | 77 s | 0.3 s |
| ESCI | D1 | 482,105 | 384 | 0.74 GB | 842 s (Stage 3) | 34.9 s |
| ESCI | D2 | 482,105 | 768 | 1.48 GB | 1,399 s | 40.8 s |
| ESCI | D3 | 482,105 | 384 | 0.74 GB | 445 s | 33.1 s |
| TREC | D1 | 1,080,171 | 384 | 1.66 GB | 2,503 s (Stage 3) | 3.0 s (2023), 1.1 s (2024) |
| TREC | D2 | 1,080,171 | 768 | 3.32 GB | 4,156 s | 2.8 s, 1.1 s |
| TREC | D3 | 1,080,171 | 384 | 1.66 GB | 1,343 s | 2.8 s, 1.1 s |

Notes on the cost table:
- Stage 6 encodes ran under `nice -n 10` on a machine not held quiet. D1 times are the Stage 3 encodes, which were
  not under nice.
- "Matrix size" is the float32 embedding matrix (the exact-search index).
- The query-plus-search times include all queries in the set (ESCI: 8,956 queries against 482,105 documents).
- New encoding time in Stage 6: 7,626 s (2 h 7 min), against the 2 h 25 min estimate.
- The WANDS D2 first chunk (132 s against 64 s) includes model warm-up.

### What we got wrong (Stage 6)

- **Claude:** the Stage 6 criteria require Hole@10 on TREC for every Dk, as the owner instructed, without flagging
  before the run that this exposes H5a and H5b. It should have been raised when the criteria were written, so the
  owner could choose to defer the TREC holes to Stage 8. It was not.
- **Claude:** the criteria's section 9 cross-check sentence is garbled ("67.2/70.9 is L1/D1 ESCI"). The intended values
  were D1 at 70.9% (ESCI), 4.6% (TREC 2023) and 13.1% (TREC 2024), and all three matched. The criteria file is left
  as hashed.

## Stage 7: L2, α tuning, hybrids, run files only (2026-12-10)

**Hashes (all logged before the step they govern):**
- `criteria/stage7_criteria.md`: 9889a0cf160cd85eb7d729cabffe2a92032623359d7d89d716b638aec1f6dc0d, 09:48:36Z, before
  any run.
- `results/stage7_alpha.json` (the locked α values): f701f0cc38adc0a71fdad37ed53a46d77f62096c7132e358c315d5b016174ab1,
  09:53:02Z.
- The hybrid phase started at 09:53:06Z. The script refuses to build hybrids unless the α file's hash is in the log.

**The one metric computed** is the α-tuning curve that section 3 requires: mean nDCG@10, C-10, full WANDS judgments,
on the 120 tuning queries only. Nothing else was scored. There is no metric on the WANDS test fold, ESCI or TREC,
and no Hole@10. This is Amendment 2's standing rule, with section 3's own exception.

**Integrity checks (all passed, 0 mismatches):**
- **L1.** Re-running the Stage 3 search, to recover raw BM25 scores, reproduced the Stage 3 top-100 order for every
  query in all four sets. The ESCI L1 rerank reproduced the Stage 3 rerank run.
- **Dk.** Re-running exact search, to recover raw similarities, reproduced the Stage 6 order for every query, for
  D1–D3 in all four sets.

**L2 (BM25, title only, k1 0.9, b 0.4).** It uses the same document set as L1, with the title as `contents`. Pyserini
skips a document whose title is empty: none in WANDS or ESCI, and **67 in TREC** (they have a description but no
title). Those 67 cannot be retrieved by L2, and in reranking they score 0. None of them was in a WANDS or ESCI judged
list, because there are none there.

| Collection | Docs indexed | Index size | Build |
|---|---|---|---|
| WANDS | 42,994 | 1.3 MB | 2.1 s |
| ESCI | 482,105 | 27.7 MB | 4.0 s |
| TREC | 1,080,104 | 47.3 MB | 6.9 s |

### α tuning (WANDS tuning fold, 120 queries; in-sample, not a result)

| α | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 | 1.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 | .7215 | .7315 | .7474 | .7592 | .7714 | .7857 | **.7870** | .7773 | .7682 | .7589 | .7449 |
| D2 | .7215 | .7268 | .7385 | .7441 | .7507 | **.7579** | .7542 | .7465 | .7353 | .7211 | .7126 |
| D3 | .7215 | .7310 | .7429 | .7584 | .7669 | **.7780** | .7768 | .7690 | .7529 | .7368 | .7279 |

- **Locked:** α = 0.6 (D1), 0.5 (D2), 0.5 (D3). No ties, so neither tie rule was needed.
- **α = 0.0** is min-max BM25 over L1's top 100, identical for every Dk (0.7215). **α = 1.0** is Dk alone.
  - Section 3 states that tuning shows L1 and Dk on these 120 queries.
  - These are tuning-fold, in-sample values. They are not reported as results and do not enter any test.
- **Shape:**
  - Every curve has a single peak at or next to 0.5.
  - The peak is 0.03–0.04 above the better endpoint.
  - TAS-B alone (α = 1.0, 0.7126) is below BM25 alone (0.7215) on this fold. The two MiniLMs are above it.

### Hybrids

- H-RRF-Dk: constant 60, top 100 of each, no tuning.
- H-WSF-Dk: per-query min-max over each top 100, absent = 0, with the locked α.
- Retrieval runs on all four sets (WANDS covers all 480 queries). Rerank runs on WANDS and ESCI: RRF over the full
  judged-list orderings, and WSF min-max over the judged list.

**Run count: 44 Stage 7 run files** in `runs/stage7/`, plus 33 tuning runs in `runs/stage7/alpha/`. The 44 are:
- L2: 4 retrieval and 2 rerank;
- L1 rerank: 2 (WANDS is new; ESCI is rewritten with raw scores);
- hybrids: 6 systems × (4 retrieval + 2 rerank) = 36.

With Stages 3 and 6, every system needed for Stage 8 now has its runs: L1, L2, D1–D3 and the six hybrids. TREC rerank
runs are not written, for the reason given in Stage 6.

### What we got wrong (Stage 7)

- Nothing found so far.
- **Two operational rules were added in the criteria before any run.** Neither was triggered:
  - when a system's top-100 scores are all equal, its documents normalise to 1.0;
  - when two tied α values are equally near 0.5, the lower α is taken.
- **One reading the owner should confirm.** For reranking, RRF fuses the full judged-list orderings rather than a
  top 100. Section 3's "top 100 of each" is written for retrieval. In reranking every judged document is in both
  lists, so I read it as not applying there. This was fixed in the criteria before any run.

## Stage 8: the 11 confirmatory tests (2026-12-10)

**Criteria.**
- `criteria/stage8_criteria.md` **v2**, sha256 7f871e77e545c81b5bafeb3902328ceb0aa6fd21b9d2117c47d6fc4674f2ba87,
  logged 11:12:36Z before any computation.
- It supersedes v1 (5d51a3ae…, kept as `criteria/stage8_criteria_v1.md`). The only change is the owner's decision to
  bias-correct the bootstrap τ distribution for H6a and H6b: each draw is shifted by τ̂ − mean τ*, and τ̂ must still
  meet 0.8. Both versions predate every Stage 8 number.

**Process.**
- All 11 raw p-values were computed, then Holm was applied (family of 11, α = 0.05).
- One false start: the first run crashed while writing the JSON, on a numpy bool. Nothing had been printed or saved.
  The run was repeated unchanged after the serialiser was fixed. It is deterministic.

**Query sets.**
- WANDS-test: 359. One of the 360 (id 366) has no positive judgment and is excluded.
- ESCI: 8,956. TREC 2023: 186. TREC 2024: 80 (LLM-generated queries).
- S-rand: 6 queries had fewer than 16 judgments and kept all of them (the criteria said 7; the 7th is 366, which is
  excluded).
- Queries left with no positive judgment, which score 0 for every system: 4 under S-rand, 14 under S-pool1.
- S-pool1 kept a mean of 12.4 judgments per query: of L1's top 16, 12.4 on average were judged.

### Results

| Test | Effect [95% CI] | Raw p | Holm p | Verdict |
|---|---|---|---|---|
| H1: D1 − L1, WANDS | R-10 −0.0117 [−0.0284, +0.0053]; C-10 +0.0134 [−0.0099, +0.0379] | 0.267 | 1.000 | **flip not detected** |
| H2a: D2 − L1, ESCI | R-10 +0.0091 [+0.0055, +0.0128]; C-10 −0.0277 [−0.0322, −0.0229] | 0.0002 | 0.002 | **does not hold**: the R-10 difference is below the 0.01 materiality threshold |
| H2b: D3 − L1, ESCI | R-10 +0.0071 [+0.0032, +0.0110]; C-10 −0.0424 [−0.0475, −0.0373] | 0.0002 | 0.002 | **does not hold**: the R-10 difference is below 0.01 |
| H3a: H-RRF-D1 − L1, ESCI | R-10 +0.0190 [+0.0166, +0.0214]; C-10 +0.0351 [+0.0317, +0.0385] | 1.000 | 1.000 | **flip not detected** (same sign) |
| H3b: H-WSF-D1 − L1, ESCI | R-10 +0.0248 [+0.0219, +0.0277]; C-10 +0.0320 [+0.0281, +0.0359] | 1.000 | 1.000 | **flip not detected** (same sign) |
| H4: ρ(E, M), 11 systems, ESCI | ρ = −0.900 (threshold ≤ −0.6) | 0.0004 | 0.002 | **holds** |
| H5a: D2 Hole@10, 2023 − 2024 (*direction seen before testing*) | +6.5 pp [+4.1, +9.1] (8.0% against 1.5%) | 0.0002 | 0.002 | **holds** (direction seen before testing) |
| H5b: Hole@10 D3 − D1, TREC23 (*direction seen before testing*) | +2.7 pp [+1.3, +4.2] | 0.0002 | 0.002 | **holds** (direction seen before testing) |
| H6a: τ, Full against S-rand | τ̂ = 0.564; CI [0.091, 0.818]; shift +0.071 | 0.912 | 1.000 | **does not hold** |
| H6b: τ, Full against S-pool1 | τ̂ = 0.273; CI [0.164, 0.418]; shift −0.026 | 0.0001 | 0.001 | **holds** |
| H6c: relative change under S-pool1, Dk − L1 | D1 −0.787 [−0.832, −0.743]; D2 −0.702 [−0.748, −0.657]; D3 −0.798 [−0.843, −0.753] | 0.0002 | 0.002 | **holds** |

**Reading H2: a flip pattern below the materiality threshold.** For D2 and D3 the ESCI pattern is present:
- the signs are opposite;
- both CIs exclude 0;
- it passes Holm.
But the rerank advantage over BM25 (+0.009 and +0.007) is under the pre-registered 0.01 threshold. Under the rules
H2a and H2b do not hold. D1's own R-10 advantage was +0.016. The C-10 deficit is large for all three.

**Reading H1: a reversed, undetected pattern on WANDS.** The point estimates are reversed relative to ESCI: D1 is
below L1 on R-10 and above it on C-10. Both CIs include 0. "Flip not detected" is all the design allows us to say.

**Reading H3: the hybrids beat L1 on both definitions.** Fusion keeps BM25's top hits, as the H3 rationale said.

**Reading H6.**
- **S-pool1:** judging only BM25's top 16 rewards BM25 and only BM25. L1's mean C-10 nDCG@10 *rises* by 13.9%, because
  its own top results are judged and the ideal shrinks. The dense systems lose 56–66%, L2 loses 50% and the hybrids
  8–32%. The 11-system ranking falls to τ = 0.27.
- **S-rand:** sparse judging alone also scrambles the ranking (τ = 0.56). Every system's C-10 nDCG@10 collapses to
  0.065–0.076, because 16 random judgments out of about 480 per WANDS query leave almost nothing judged in anyone's
  top 10.
- **What that means for H6a:** the prediction (ranking preserved, τ ≥ 0.8) fails. At this sparsity the nDCG values
  sit near a floor where differences between systems are mostly noise. "Sparsity alone is harmless" is not supported
  at 16 judgments per query on WANDS. Whether it holds at ESCI-like sparsity on a smaller pool is not tested here.
- **Hybrids under S-pool1, descriptive and outside the family:** every hybrid's relative change minus L1's is
  between −0.22 and −0.46, with all CIs excluding 0. They lose less than the dense systems and more than L1.

### nDCG@10 for all 11 systems (descriptive), with Hole@10 beside every C-10 value

| System | ESCI R-10 | ESCI C-10 (Hole@10) | WANDS-test R-10 | WANDS-test C-10 (Hole@10) |
|---|---|---|---|---|
| L1 | 0.6949 | 0.2956 (66.5%) | 0.8278 | 0.6776 (20.4%) |
| L2 | 0.6979 | 0.3233 (63.3%) | 0.7686 | 0.7011 (9.5%) |
| D1 | 0.7105 | 0.2710 (70.9%) | 0.8161 | 0.6910 (18.2%) |
| D2 | 0.7040 | 0.2680 (70.1%) | 0.8049 | 0.6604 (20.6%) |
| D3 | 0.7020 | 0.2532 (72.7%) | 0.8096 | 0.6791 (19.5%) |
| H-RRF-D1 | 0.7139 | 0.3307 (64.3%) | 0.8574 | 0.7529 (14.1%) |
| H-RRF-D2 | 0.7071 | 0.3274 (64.2%) | 0.8474 | 0.7257 (16.7%) |
| H-RRF-D3 | 0.7098 | 0.3215 (65.1%) | 0.8509 | 0.7426 (14.5%) |
| H-WSF-D1 | 0.7197 | 0.3277 (65.0%) | 0.8518 | 0.7359 (15.5%) |
| H-WSF-D2 | 0.7106 | 0.3291 (64.5%) | 0.8430 | 0.7091 (18.1%) |
| H-WSF-D3 | 0.7132 | 0.3288 (65.0%) | 0.8518 | 0.7275 (16.4%) |

**Sensitivity, outside the family: ESCI released-code gains.** Every Δ keeps its sign. The R-10 Δ for D2 (+0.007)
and D3 (+0.004) stays below 0.01. D1 is +0.012 on R-10 and −0.027 on C-10.

### Unexpected

- **The Hole@10 denominator for short result lists, a rule neither criteria version fixed.**
  - On ESCI, BM25 returns fewer than 10 results for 147 queries (41 get none), and title-only BM25 for 175. The dense
    and hybrid systems always return 100.
  - Stage 8 divides by 10, so missing slots are not holes. That gives L1 66.5%.
  - Stage 3 divided by the number returned, scoring a query with no results as 100% holes. That gave 67.2%.
  - Under the Stage 3 formula the E ranks and ρ = −0.90 are unchanged, so H4's verdict does not depend on it.
  - Both figures are now stated, with their definitions.
- **L2 (title-only BM25) beats L1 on C-10 on both collections** (ESCI 0.323 against 0.296; WANDS 0.701 against 0.678),
  with the fewest holes (9.5% on WANDS). On ESCI it is about level with L1 on R-10 (0.698 against 0.695). On WANDS it
  is well below L1 on R-10 (0.769 against 0.828).
- **Every hybrid beats every single system on C-10**, on both collections.
- **H6a's failure comes from a floor effect**, not from bias against any system class (see "Reading H6").

### What we got wrong (Stage 8)

- **Claude:** neither Stage 8 criteria version fixed the Hole@10 denominator for queries with fewer than 10 results.
  Stage 3 and Stage 8 used different conventions. It is disclosed above, and the confirmatory result does not depend
  on it, but it should have been pinned in step A.
- **Claude (design, recorded):** S-rand's "16 random judgments" was pre-registered without checking what share of a
  WANDS query's judgments that is (about 3%). At that sparsity the nDCG values hit a floor, so H6a tests near-noise
  rather than "sparsity alone". The test stands as run, and its verdict (does not hold) is reported as is.

## Stage 9: does the ESCI pattern travel to WANDS? (notes only, 2026-12-11)

No computation. Every number below is already in `results/stage8_tests.json` or the Stage 3 record.

**Answer: disagreement, as predicted.** Section 7 defines agreement as the ESCI pattern (whether dense ranks above or
below BM25 under each definition) appearing on WANDS as well.
- **ESCI (D1 against L1), known since Stage 3 and not re-tested (§1):** dense above BM25 when reranking the judged
  list (R-10 +0.016), dense below BM25 on catalogue retrieval (C-10 −0.025).
- **WANDS test fold (H1, n = 359):** R-10 −0.012 [−0.028, +0.005], C-10 +0.013 [−0.010, +0.038].
  - The ESCI pattern does not appear: **flip not detected**.
  - The point estimates lean the other way, but neither difference is distinguishable from zero.
  - So the statement is "the ESCI pattern is not reproduced on WANDS". It is not "WANDS shows the reverse".

**Attribution: judgment density.** This was the pre-registered explanation, and two confirmatory results support it.
- **H4 (holds):**
  - Across the 11 systems on ESCI, the more a system's top 10 goes unjudged relative to BM25, the more it loses on
    catalogue retrieval relative to reranking. Spearman ρ = −0.90; Holm p = 0.002.
  - The ESCI flip is the extreme case of that gradient, not a property of dense retrieval as such.
- **H6c (holds):**
  - On WANDS itself, cutting the judgments down to BM25's top 16 reproduces an ESCI-like penalty.
  - BM25's catalogue score rises (+13.9%), while each dense model's relative change is 70–80 points worse than BM25's.
  - So the same queries and products produce the ESCI-type pattern once the judgments are sparse and pooled from one
    lexical system.
- **Consistent with both:** WANDS is even-handed. Its D1 and L1 hole rates are not distinguishable: −1.9 pp
  [−4.0, +0.2] in Stage 3, and 18.2% against 20.4% on the test fold.

**Limits of the attribution.**
- WANDS and ESCI also differ in retailer, catalogue, query source and label scheme.
- H4 and H6c show that judgment sparsity and pooling are *sufficient* to produce the pattern. They do not show it is
  the only difference that matters.

**Not settled: sparsity alone against a lexical pool.**
- H6 was meant to separate "sparse judging alone" (S-rand) from "sparse judging plus a one-system lexical pool"
  (S-pool1).
- S-pool1 clearly reorders systems against dense (H6b and H6c hold).
- But H6a's S-rand collapsed every system's nDCG@10 to 0.065–0.076: 16 random judgments out of about 480 per WANDS
  query leaves almost nothing judged in any top 10. Its τ = 0.56 therefore reflects a floor, not a test of sparsity.
- **The S-rand against S-pool1 contrast is inconclusive.** We cannot say from this study whether sparsity without pool
  bias would have preserved the ranking.

## Stage 10: strata on ESCI, D1 against L1 (2026-12-11). Exploratory-with-prediction

Run per `criteria/stage10_criteria.md` (sha256 e313435b…, hashed before any Stage 10 computation). These three tests
sit outside the H1–H6 family, and Holm is applied within these three only. **Every result in this section is
exploratory-with-prediction.** Script: `scripts/stage10_strata.py`; aggregates: `results/stage10_strata.json`.

**C8 check (passed).**
- The Stage 2 rules, copied into `psb/stage2_rules.py`, reproduce every Stage 2 ESCI-small share to 6 decimals:
  n 29,844; brand 0.132120; model 0.025633; head 0.024628; torso 0.063798; tail 0.182382; unseen 0.729192; mean
  words 3.898908.
- The five functions are byte-identical to `scripts/stage2_queries.py`.
- Per-query nDCG@10 and Hole@10 match the Stage 8 values exactly (max difference 0).

**Strata sizes (ESCI-small test, 8,956 queries).** All are at least 100, so all three tests ran.

| Stratum | n | Against | n |
|---|---|---|---|
| head | 269 | torso | 568 |
| tail | 1,655 | unseen | 6,464 |
| model number | 230 | no model number | 8,726 |
| brand | 1,194 | no brand | 7,762 |
| ≤ 3 words | 4,094 | ≥ 4 words | 4,862 |

**Tests.** A = C10_L1 − C10_D1 (L1's catalogue advantage); F = flip size (criteria section 4). Paper gains; stratified
unpaired bootstrap, 10,000 resamples.

| Test | Prediction | Δ [95% CI] | raw p | Holm p | Verdict |
|---|---|---|---|---|---|
| S10a | A larger for model-number queries | +0.084 [+0.046, +0.123] | 0.0002 | 0.0006 | holds |
| S10b | A larger for brand queries | −0.026 [−0.042, −0.010] | 0.002 | 0.004 | **does not hold: reversed** |
| S10c | F larger for tail than head | +0.041 [+0.012, +0.071] | 0.006 | 0.006 | holds |

- **S10b went the wrong way, and clearly.** L1's catalogue advantage is close to nothing on brand queries (A = 0.002)
  and 0.028 elsewhere. The prediction is wrong for this data and this brand rule.
- **Sensitivity checks (no verdicts):**
  - Tail or unseen, against head: F Δ +0.048 [+0.020, +0.076].
  - Released-code gains: S10a +0.097 [+0.057, +0.138]; S10b −0.023 [−0.040, −0.007]; S10c +0.043 [+0.013, +0.074].
  - The directions are unchanged.

**Descriptive strata (means; CIs in the JSON).** D1 − L1 is dense minus BM25. Hole@10 is ÷ 10.

| Stratum | n | R-10 D1 − L1 | C-10 D1 − L1 | A | F | Hole L1 | Hole D1 |
|---|---|---|---|---|---|---|---|
| all | 8,956 | +0.016 | −0.025 | 0.025 | 0.040 | 66.5% | 70.9% |
| head | 269 | +0.060 | +0.065 | −0.065 | −0.005 | 80.4% | 77.8% |
| torso | 568 | +0.021 | +0.005 | −0.005 | 0.016 | 70.7% | 73.7% |
| tail | 1,655 | +0.016 | −0.020 | 0.020 | 0.036 | 64.2% | 68.4% |
| unseen | 6,464 | +0.013 | −0.032 | 0.032 | 0.045 | 66.1% | 71.0% |
| ≤ 3 words | 4,094 | +0.023 | −0.039 | 0.039 | 0.061 | 66.7% | 74.2% |
| ≥ 4 words | 4,862 | +0.009 | −0.013 | 0.013 | 0.022 | 66.3% | 68.1% |
| model | 230 | +0.002 | −0.106 | 0.106 | 0.108 | 51.3% | 67.3% |
| no model | 8,726 | +0.016 | −0.023 | 0.023 | 0.038 | 66.9% | 71.0% |
| brand | 1,194 | +0.021 | −0.002 | 0.002 | 0.024 | 56.5% | 58.5% |
| no brand | 7,762 | +0.015 | −0.028 | 0.028 | 0.043 | 68.0% | 72.8% |

**What the strata show (descriptive, noticed after the results; not tested).**
- **Head queries show no flip.** Dense is ahead of BM25 under both definitions (+0.060 and +0.065). n = 269, so the
  estimate is wide.
- **L1's catalogue advantage tracks the hole gap.** Where D1's top 10 is much less judged than L1's, A is large
  (model numbers: +16.0 pp more holes, A 0.106). Where the gap is small or reversed, A is small or negative (brand
  +2.0 pp, A 0.002; head −2.6 pp, A −0.065). This is the same direction as H4, now within one system pair across
  query types. It is an observation, not a test, and it cannot separate "BM25 matches exact tokens better" from "the
  judgments were collected where BM25-like systems look".
- **Brand caveat (criteria C8).** The brand lexicon is built from ESCI's own `product_brand` field. "Brand query" here
  means "names a brand the catalogue carries often", which may be why these queries are better judged for both
  systems (L1 holes 56.5% against 68.0%).

### What we got wrong (Stage 10)

- **The brand prediction.** We expected brand names to favour exact lexical match, as model numbers do. On ESCI with
  this lexicon, they do not: the effect is reversed and significant. Reported as a failed prediction.

## Stage 11: cost (operational, no hypotheses)

- **Discarded run (2026-12-12):** a timing run started at 14:22 local time and passed the pre-timing checks, but the laptop was closed and moved partway through, so its timings are invalid. The owner's kill at 21:31 did not stop it: it was found still alive at 21:32 and force-killed at 21:33. It wrote no results file; its only output was a log, overwritten at 21:02 by a second run that the checks refused because the first was still running (moved to `data/derived/superseded/stage11_discarded_2026-12-12/`, not used).
- **Valid run:** 2026-12-12, 21:38 to 21:55 local time, from a plain Terminal, per `criteria/stage11_criteria.md`
  (sha256 5f8009e0…, hashed before any timing). Script: `scripts/stage11_cost.py`; aggregates:
  `results/stage11_cost.json`.

**Latency is from one machine and is indicative only.** It is not a benchmark of the systems or the hardware.
- **Machine:** Apple M4 (4 performance and 6 efficiency cores), 24 GB RAM, macOS 27.2.1 (26B131), on AC power, Low
  Power Mode off.
- **Software:** Python 3.12.6, torch 2.15.0 (4 intra-op threads, the default), numpy 2.5.5, sentence-transformers
  6.3.0, Pyserini 2.5.0, OpenJDK 21.0.13.
- **Quiet-machine checks:** all four passed at the start (1-minute load 1.64) and at the end (1.24).
- **Method:** one process, one query at a time, 50 warm-up queries, 3 timed repeats. Each query's value is the median
  of its repeats; the median and p95 are across queries. ESCI uses a seeded 1,000-query sample; TREC uses all 266
  queries.
- **What one query's latency covers:** raw query in, ranked top 100 out.
  - **Dense latency includes query encoding**, as well as exact search over the whole matrix and top-100 selection.
  - **Hybrids are end to end:** the BM25 retrieval, then the dense retrieval on CPU, then fusion.
- **Repeat stability:** the three repeat medians agree within 0.7 ms for every system. The one exception is TREC
  L1, whose first repeat was 0.8 ms slower (2.3 ms against 1.5 ms); taking each query's median handles that.

**Cost per system.** Sizes are bytes on disk ÷ 10⁶. Hybrid size is the L1 index plus the Dk matrix.

| Collection | System | Size on disk | Build / encode | CPU median | CPU p95 | MPS median | MPS p95 | Top-100 identical | Top-10 identical |
|---|---|---|---|---|---|---|---|---|---|
| ESCI | D1 | 741 MB | 14.0 min | 20.8 ms | 22.0 ms | 14.6 ms | 15.0 ms | 95.5% | 99.1% |
| ESCI | D2 | 1,481 MB | 23.3 min | 36.1 ms | 37.5 ms | 20.0 ms | 20.9 ms | 88.2% | 99.1% |
| ESCI | D3 | 741 MB | 7.4 min | 17.4 ms | 18.6 ms | 12.5 ms | 12.6 ms | 96.3% | 99.4% |
| ESCI | L1 | 56 MB | 9.7 s | 0.9 ms | 1.2 ms | – | – | 100.0% | 100% |
| ESCI | L2 | 28 MB | 4.0 s | 0.8 ms | 1.0 ms | – | – | 100.0% | 100% |
| ESCI | H-RRF-D1 | 796 MB | 14.2 min | 22.2 ms | 23.6 ms | – | – | 96.9% | 99.7% |
| ESCI | H-WSF-D1 | 796 MB | 14.2 min | 22.4 ms | 23.7 ms | – | – | 96.4% | 99.2% |
| ESCI | H-RRF-D2 | 1,537 MB | 23.5 min | 37.2 ms | 38.6 ms | – | – | 94.9% | 100.0% |
| ESCI | H-WSF-D2 | 1,537 MB | 23.5 min | 37.3 ms | 38.7 ms | – | – | 92.4% | 99.6% |
| ESCI | H-RRF-D3 | 796 MB | 7.6 min | 18.5 ms | 19.8 ms | – | – | 97.8% | 99.6% |
| ESCI | H-WSF-D3 | 796 MB | 7.6 min | 18.5 ms | 19.8 ms | – | – | 97.8% | 99.6% |
| TREC | D1 | 1,659 MB | 41.7 min | 38.5 ms | 40.7 ms | 24.2 ms | 24.9 ms | 98.1% | 100.0% |
| TREC | D2 | 3,318 MB | 69.3 min | 65.1 ms | 68.0 ms | 38.3 ms | 39.7 ms | 94.7% | 99.2% |
| TREC | D3 | 1,659 MB | 22.4 min | 34.1 ms | 36.8 ms | 21.6 ms | 22.1 ms | 98.1% | 100.0% |
| TREC | L1 | 187 MB | not recorded | 1.5 ms | 2.9 ms | – | – | 100.0% | 100% |
| TREC | L2 | 47 MB | 6.9 s | 1.3 ms | 2.1 ms | – | – | 100.0% | 100% |

- **Model weights, separate from the sizes above:** D1 133 MB, D2 265 MB, D3 91 MB (safetensors).
- **Build and encode times are reused records** (criteria C8), taken under different conditions.
  - D1 is the Stage 3 encode, on MPS and not under `nice`. D2 and D3 are the Stage 6 encodes, under `nice -n 10`.
  - None was taken on a held-quiet machine, so they are rough.
  - TREC L1's index build time was never recorded, and it was not rebuilt.
  - Hybrid build time is L1 plus Dk. The α tuning is not counted.

**What the cost figures show (one machine, indicative).**
- **BM25 is roughly 20–45 times faster per query than exact dense search on CPU,** and the L1 index is about 13–26 times smaller
  than a dense matrix on ESCI.
- **MPS cuts dense latency by about 28–45%.** Most of the remaining time is probably query encoding and the copy back
  to the CPU (not measured separately).
- **Fusion adds almost nothing:** a hybrid costs about BM25 plus dense (≈ 1–1.5 ms over the dense system alone).
- **Dense latency grows with matrix size:** TREC (1.08 M documents) is about 1.8–2 times ESCI (0.48 M) on CPU.
  D2 (768 dimensions) is about 1.7–2 times D1 and D3 (384).

**Agreement with the run files (a check, not a quality metric).**
- Every BM25 list is identical to its run file.
- The dense and hybrid lists are identical at top 100 for 88–98% of queries, and at top 10 for 98.8–100%.
- D2 on ESCI is the lowest at top 100 (88.2% on both CPU and MPS). Its top 10 is identical for 99.1% on CPU and 98.8%
  on MPS.
- Where lists differ, the first difference is usually deep: the median first-differing rank is 29–96, depending on
  the system. A few ESCI queries differ from rank 1 (at most 12 of 1,000 differ within the top 10, D2 on MPS).
- The run files were made with batched encoding and batched matrix products. The timed path encodes and searches one
  query at a time. That is consistent with float-level differences reordering near-tied documents, but we did not
  check it further.
- Untimed follow-up script: `scripts/stage11_agreement.py`, which reuses the timing script's retrieval code. Its
  top-100 shares reproduce the timed run's exactly; results are in the `agreement` block of `results/stage11_cost.json`.

### What we got wrong (Stage 11)

- **Stage 3 did not log TREC L1's index build time,** so one build time is missing.
- **The first attempt at a valid run was spoiled by moving the laptop mid-run,** and the kill did not take. The
  pre-timing check caught the leftover process. Lesson: run timing from a terminal that stays put, and confirm a kill
  with `pgrep`.
