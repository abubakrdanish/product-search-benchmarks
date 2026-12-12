# Stage 11 criteria: cost (operational, no hypotheses)

Written 2026-12-11, before any Stage 11 timing. Hashed into `logs/criteria_hashes.log`.

Governed by `PREREGISTRATION.md` §7 (sha256 61b546dd…, with Amendments 1 and 2):

> - **Stage 11 (cost):** index size, build time and query latency per system. Latency needs a quiet machine; the owner
>   is told before it starts.

Stage 11 tests nothing. No nDCG or other quality metric is computed. Every latency figure is from one machine and is
indicative only.

## 1. Systems and collections

- **ESCI-small (482,105 products):** all 11 systems: L1, L2, D1, D2, D3, H-RRF-D1/D2/D3, H-WSF-D1/D2/D3.
- **TREC (1,080,171 documents, L1's document set):** the 5 single systems L1, L2, D1, D2, D3.
- **Settings:** exactly as frozen in Stages 3, 6 and 7. Top 100 returned; BM25 k1 0.9, b 0.4; dense models at the
  pinned revisions, max_seq_length 128, D1 and D3 normalised, D2 unnormalised dot product; RRF constant 60, depth
  100; WSF α D1 0.6, D2 0.5, D3 0.5 (`results/stage7_alpha.json`, f701f0cc…).

## 2. Size on disk

- **BM25 (L1, L2):** total bytes of every file in the Lucene index directory (`indexes/bm25-<c>`,
  `indexes/bm25-title-<c>`).
- **Dense (D1–D3):** bytes of the float32 document-embedding files (`.npy`) the system searches.
- **Model weights:** bytes of each dense model's weight file at its pinned revision, reported separately. It is the
  same for every collection.
- **Hybrids:** L1 index + the Dk matrix. Fusion adds no stored structure.

## 3. Build or encode time (reused records; nothing is rebuilt)

| System | Source |
|---|---|
| L1 ESCI | Stage 3 build log, `bm25_index_s` |
| L1 TREC | Stage 3 build log, if recorded; otherwise reported as "not recorded" (not rebuilt) |
| L2 | Stage 7 prep log, `L2.<c>.index_s` |
| D1 | Stage 3 encode (`results/stage6_cost.json`, reused embeddings) |
| D2, D3 | Stage 6 encode, `results/stage6_cost.json` |
| Hybrids | L1 build + Dk encode. The α tuning cost is not counted |

The records were taken under different conditions (some under `nice -n 10`, none on a held-quiet machine). Each is
reported with its source and condition.

## 4. Latency

- **Query sample (ESCI):**
  - The ESCI-small test query ids, sorted ascending as integers, permuted with `np.random.default_rng(20261208)`.
  - The first 1,000 are the timed sample. The next 50 are the warm-up queries (disjoint from the timed sample).
- **TREC:** all 266 TREC23 and TREC24 test queries (fewer than 1,000), timed in ascending (year, id) order. The
  warm-up is the same 50 ESCI warm-up query strings, run against the TREC index or matrix.
- **What one query's latency covers (wall clock, `time.perf_counter_ns`):** the raw query string in, the ranked top
  100 out.
  - **BM25:** one `LuceneSearcher.search(query, k=100)` call, single-threaded.
  - **Dense:** encode the one query, exact search over the whole document matrix (matrix–vector product), select the
    top 100 with the Stage 6 tie rule (score desc, docid asc).
  - **Hybrid (end to end):** the BM25 retrieval, then the dense retrieval (CPU), then fusion (RRF or WSF, Stage 7
    code). All three are inside the timed span.
- **Devices:**
  - **CPU (primary):** query encoding and the matrix search on CPU; the matrix is a float32 numpy array in memory.
  - **MPS (reported separately, single dense systems only):** query encoding on MPS; the matrix held as a float32
    torch tensor on MPS, the product and a top-200 preselection on MPS, then the result copied to CPU and the Stage 6
    tie rule applied. The copy to CPU is inside the timed span, so the GPU work is complete when the timer stops.
  - Hybrids are timed on CPU only.
- **Process and threads:** one Python process, one query at a time (batch size 1). Library default thread counts
  (torch intra-op threads, Accelerate BLAS) are left as they are and recorded. No other benchmark runs at the same
  time.
- **Order:** for each collection, then each system in the order L1, L2, D1, D2, D3, H-RRF-D1, H-WSF-D1, H-RRF-D2,
  H-WSF-D2, H-RRF-D3, H-WSF-D3 (CPU), then D1–D3 on MPS:
  - load the index or matrix and model (not timed; load time recorded);
  - run the 50 warm-up queries (not recorded);
  - run 3 timed repeats, each over the whole query sample in the same order.
- **Statistics:**
  - Each query's latency is the median of its 3 repeats.
  - Reported per system: the median and the p95 (`np.percentile`, linear) of those per-query latencies, in
    milliseconds. Also reported: the mean, and the median of each repeat separately as a stability check.
  - No CIs and no comparisons between systems are tested.
- **Correctness check (not a quality metric):** for each timed system, the top-100 list from the first timed repeat
  is compared with the existing run file (Stages 3, 6, 7) for the same query. The share of queries with an identical
  list is reported. CPU and MPS dense scores can differ in the last float bits from the Stage 6 MPS encodes, so a
  share below 1 is reported, not treated as a failure.

## 5. Machine and quiet-machine preconditions

- **Recorded:** chip, physical core counts (performance and efficiency), RAM, macOS version and build, Python,
  torch, numpy, sentence-transformers, Pyserini and JDK versions, power source and Low Power Mode, and the 1-minute
  load average at the start and end.
- **Preconditions, checked by the script before any timing (if any fails, no timing runs and the owner is told):**
  - on AC power;
  - Low Power Mode off;
  - 1-minute load average below 2.0;
  - no other project script, Pyserini, Java or trec_eval process running (`pgrep`).
- The names (no paths) and CPU shares of the five busiest processes are recorded at start and end.
- The owner is told before timing starts (§7).

## Part C: rules the owner's instruction and §7 leave undefined (choice fixed here)

- **C1. Warm-up queries:** the next 50 ids in the same seeded permutation, disjoint from the timed 1,000. TREC reuses
  the same 50 ESCI strings, since TREC has only 266 queries.
- **C2. TREC sample:** all 266 queries, because there are fewer than 1,000.
- **C3. Per-query value:** the median of the 3 repeats. The median and p95 are then taken across queries.
- **C4. Threads:** library defaults, recorded. "Single process" is read as one process, one query at a time, not as
  one thread.
- **C5. MPS scope:** single dense systems only; hybrids are timed on CPU.
- **C6. Dense search:** exact (brute-force) search, as in Stage 6. No approximate index is built.
- **C7. Size of a hybrid:** L1 index plus the Dk matrix; model weights listed separately.
- **C8. Build times:** reused records only. Anything missing is reported as "not recorded", not rebuilt.
- **C9. Quiet-machine thresholds:** AC power, Low Power Mode off, 1-minute load average below 2.0, and no project
  processes running.
