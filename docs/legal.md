# Data licences and permitted use

Every licence statement below was fetched from the source on **2026-12-08** (pages read 2026-12-08T06:05Z to 06:20Z UTC),
before any data file was downloaded. Quotations are verbatim. Full licence texts are saved in `docs/licences/`
(SHA-256 listed at the end). This file records what each source states; it is not legal advice.

**Project-wide rules, whatever the licence allows:** raw data, and anything derived from it at row level (run files,
embeddings, indexes, per-query tables carrying query text or product text), stays under `data/`, `runs/` or
`indexes/`. All three are gitignored, and none of it is redistributed. Only aggregate statistics, code, and per-query
metric values keyed by official query ids are committed. No source's name, data or published results is used to
describe how any company's production search system works.

---

## 1. Shopping Queries Dataset (ESCI): Apache-2.0 (correction to the brief)

**The brief expected CC-BY-NC-SA. The source states Apache-2.0.**

Source: https://github.com/amazon-science/esci-data (HEAD 7916cdf6ab, 2024-10-07). The `LICENSE` file has been
unchanged since the initial commit 02f244c93c of 2022-04-21.

README, section "License", verbatim:

> This project is licensed under the Apache-2.0 License.

`LICENSE` is the Apache License, Version 2.0, January 2004. Clause 2, verbatim:

> 2. Grant of Copyright License. Subject to the terms and conditions of this License, each Contributor hereby grants
> to You a perpetual, worldwide, non-exclusive, no-charge, royalty-free, irrevocable copyright license to reproduce,
> prepare Derivative Works of, publicly display, publicly perform, sublicense, and distribute the Work and such
> Derivative Works in Source or Object form.

Clause 4 opens, verbatim:

> 4. Redistribution. You may reproduce and distribute copies of the Work or Derivative Works thereof in any medium,
> with or without modifications, and in Source or Object form, provided that You meet the following conditions:

The conditions that follow cover notices and attribution. I found no CC-BY-NC-SA statement anywhere in the
repository's README or LICENSE.

- **Permitted:** download, local use and analysis, including commercial use. Redistribution is allowed with the
  licence and notices.
- **We do anyway:** no redistribution (project rule), and we cite Reddy et al. 2022 (arXiv:2206.06588).
- **Caveat:** Apache-2.0 is a software licence applied here to data. If a CC-BY-NC-SA statement exists somewhere
  else (a paper, a dataset card, a mirror), the more restrictive reading should win. Our use, non-commercial research
  with no redistribution, fits both.

## 2. WANDS (Wayfair): MIT

Source: https://github.com/wayfair/WANDS (HEAD 3b74dcf4ba, 2022-01-18).

README, section "License", verbatim:

> Distributed under the `MIT` License. See `LICENSE` for more information.

`LICENSE`, verbatim (grant and condition):

> MIT License
>
> Copyright (c) 2021 ecir2022
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
> documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
> rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to
> permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of
> the Software.

The README also asks: "Please cite this paper if you are building on top of or using this dataset" (Chen et al.,
ECIR 2022).

- **Permitted:** any use, with the notice kept. **We do anyway:** no redistribution, and we cite the paper.

## 3. AmazonQAC: CDLA-Permissive-2.0

Source: https://huggingface.co/datasets/amazon/AmazonQAC. The dataset is not gated. Its card front matter, verbatim:
`license: cdla-permissive-2.0`.

Licence text (SPDX plain text, saved in full), clauses 1 to 3 verbatim:

> 1.1. A Data Recipient may use, modify, and share the Data made available by Data Provider(s) under this agreement
> if that Data Recipient follows the terms of this agreement.
>
> 2.1. A Data Recipient may share Data, with or without modifications, so long as the Data Recipient makes available
> the text of this agreement with the shared Data.
>
> 3.1. This agreement does not impose any restriction or obligations with respect to the use, modification, or
> sharing of Results.

Clause 5.4, verbatim:

> "Results" means any outcome obtained by computational analysis of Data, including for example machine learning
> models and models' insights.

- **Permitted:** use and analysis. Aggregate statistics count as "Results" and are unrestricted.
- **We do anyway:** no redistribution of rows. We download the 20K test split and stream a sample of train; the full
  train set (20 parquet parts, 395M rows) is never downloaded. We cite Everaert et al., EMNLP 2024.
- **Use restriction (project, not licence):** AmazonQAC stands in for the distribution of demand in Stage 2 only. It
  is never used as a measurement collection, and it is never described as showing how any production system ranks.

## 4. TREC Product Search 2023 and 2024: no licence on the NIST pages; Apache-2.0 on the track's copies

- **NIST** (https://trec.nist.gov/data/product2023.html and product2024.html): these pages link the topics and qrels
  (`2023-test-queries.tsv`, `2023-product-qrels.txt`, `2024-test-queries.tsv`, `2024-qrels.txt`). **They carry no
  licence or terms-of-use statement.** The directory index https://trec.nist.gov/data/product/ returned HTTP 403.
  The general data page https://trec.nist.gov/data.html has no terms either.
- **Track organisers' Hugging Face copies:**
  - Corpus `trec-product-search/product-search-corpus`: card verbatim `license: apache-2.0`.
  - `trec-product-search/product-search-2024-queries`: `license: apache-2.0`.
  - `trec-product-search/Product-Search-Qrels-v0.1` (gated, auto-approved): `license: apache-2.0`.
  - `product-search-2023-queries` and `product-search-2023-qrels`: no licence stated.
- **Upstream:** the corpus is built from ESCI (Apache-2.0, section 1) plus the ESCI-S metadata
  (https://github.com/shuttie/esci-s). ESCI-S README verbatim: "This project is licensed under the Apache-2.0
  License."
- **Permitted (my reading):** research use of the topics, qrels and corpus. The corpus and the track's copies are
  under Apache-2.0. The NIST qrels are distributed openly for evaluation, with no stated terms.
- **We do anyway:** no redistribution of the corpus, topics or qrels. Results cite the track overviews.
- **Not verified:** a licence on the NIST-hosted qrels themselves. None is stated anywhere I could read.

## 5. Home Depot Product Search Relevance (Kaggle): excluded

Home Depot (Kaggle) search terms were used privately for a Stage 2 side check and are excluded from this project because the competition's data-use rules could not be confirmed.

---

## What this permits, in one place (confirmed before any download)

| Source | Licence as stated | Download | Local analysis | Commit aggregates | Redistribute rows |
|---|---|---|---|---|---|
| ESCI | Apache-2.0 | yes | yes | yes | not by us (project rule) |
| WANDS | MIT | yes | yes | yes | not by us |
| AmazonQAC | CDLA-Permissive-2.0 | test split plus streamed train sample | yes | yes | not by us |
| TREC Product Search | none stated on the NIST pages; Apache-2.0 on the track's corpus and copies | yes | yes | yes, metrics keyed by official query ids | not by us |

## Licence files saved (SHA-256)

```
09e8a9bcec8067104652c168685ab0931e7868f9c8284b66f5ae6edae5f1130b  docs/licences/ESCI-esci-data-LICENSE-Apache-2.0.txt
e3ce14610132897db9f64e21d7871a7a60c0bc04364ec61e4faa99643c5072d6  docs/licences/WANDS-LICENSE-MIT.txt
4531a67d443284d93ffed0803df5b10634aff21c3d77e381f2d48af01d875868  docs/licences/AmazonQAC-CDLA-Permissive-2.0.txt
```
