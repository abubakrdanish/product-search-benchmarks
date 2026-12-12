# External timestamp for the pre-registration

| Item | Value |
|---|---|
| Commit holding the frozen files | `d6c956be160ca28a3762b56084f35fa5cc053204` |
| Annotated tag | `prereg-v1` (tag object `7d5284725a514891be254b761857e5d1411a78cf`, points at the commit above) |
| Files in that commit | `PREREGISTRATION.md`, `criteria/stage2_criteria.md`, `criteria/stage3_criteria.md`, `logs/criteria_hashes.log` |
| PREREGISTRATION.md sha256 | `273da7e68d4fa2912ffd14b85e5b4efaf29fa1e50ed3feb6269febe49a0485f6` |
| sha256 recomputed from GitHub's copy at that commit | same value (fetched via the contents API at `ref=d6c956be…`, 2026-12-08) |
| GitHub-side push time | **2026-12-08T11:03:01Z**: repository activity API (`GET /repos/{owner}/{repo}/activity`), `activity_type: branch_creation`, `ref: refs/heads/main`, `after: d6c956be…`, activity id 53696184956 |
| Repository `pushed_at` after the tag push | 2026-12-08T11:03:10Z |
| Repository visibility at push | public |

Criteria files at the frozen commit match their last entries in `logs/criteria_hashes.log`:
`stage2_criteria.md` 55d15129…, `stage3_criteria.md` 84ecbe14….

Commit and tag dates are set by the local machine and are not evidence. The external evidence is GitHub's
server-recorded push time above. The public events API (`/events`) had not yet listed the push when this was written.
No confirmatory (Stage 5 or later) result existed at that time.

## Entry 2: PREREGISTRATION.md with Amendment 1 (POST-HOC)

| Item | Value |
|---|---|
| Commit | `516e93dc50fdb0ede55707752f572094fc1a1e51` |
| PREREGISTRATION.md sha256 (with Amendment 1) | `cd6c979055edb0f4f87268da656fdcb46d3c329131e0d550bc642c46de6adca8` |
| sha256 recomputed from GitHub's copy at that commit | same value (contents API, `ref=516e93dc…`, 2026-12-09) |
| GitHub-side push time | **2026-12-09T07:53:45Z**: repository activity API, `activity_type: push`, `ref: refs/heads/main`, `after: 516e93dc…`, activity id 53843527949 |
| Local hash-log time of the amendment | 2026-12-09T06:25:52Z (`logs/criteria_hashes.log`; system clock) |
| Repository visibility | public |

The amendment was hashed locally before the plain-text diagnostic ran (06:26:35Z to 07:09:06Z) but pushed after it.
GitHub's time proves only that the amendment existed by 07:53:45Z, after the diagnostic. Its pre-result status rests on
the local hash log alone. The original pre-registration's external timestamp (entry 1) is unaffected.

## Entry 3: PREREGISTRATION.md with Amendment 2 (POST-HOC)

| Item | Value |
|---|---|
| Commit | `1952c52f98bc2b6c6d38a2537594d53a79b2e2c3` |
| PREREGISTRATION.md sha256 (with Amendments 1 and 2) | `61b546dd4e5dbd5d8eb7372d896c22842ddab780a5d8d53b5a0ba21444916885` |
| sha256 recomputed from GitHub's copy at that commit | same value (contents API, `ref=1952c52f…`, 2026-12-09) |
| GitHub-side push time | **2026-12-09T11:25:10Z**: repository activity API, `activity_type: push`, `ref: refs/heads/main`, `after: 1952c52f…`, activity id 53870038573 |
| Local hash-log time of the amendment | 2026-12-09T11:24:56Z (`logs/criteria_hashes.log`; system clock) |
| Repository visibility | public |

Amendment 2 was written after Stage 6 results were seen and says so. It was pushed 14 s after its local hash, with no
measurement in between. The standing rule it sets (Stages 7 onward produce run files only) is timestamped from
11:25:10Z.

## Entry 4: Stage 7 criteria and locked α values

| Item | Value |
|---|---|
| Commit | `2fd196641ab64353be6565d964d0e96df96a71fc` |
| `criteria/stage7_criteria.md` sha256 | `9889a0cf160cd85eb7d729cabffe2a92032623359d7d89d716b638aec1f6dc0d` (local hash log 2026-12-10T09:48:36Z) |
| `results/stage7_alpha.json` sha256 | `f701f0cc38adc0a71fdad37ed53a46d77f62096c7132e358c315d5b016174ab1` (local hash log 09:53:02Z); GitHub's copy at this commit hashes to the same value |
| Locked α | D1 0.6, D2 0.5, D3 0.5 |
| GitHub-side push time | **2026-12-10T10:27:49Z**: repository activity API, `activity_type: push`, `ref: refs/heads/main`, `after: 2fd19664…`, activity id 54035874095 |

The α values were locked and hashed locally before any hybrid run existed (the hybrids were built from 09:53:06Z).
GitHub's time proves only that they existed by 10:27:49Z. No Stage 8 metric has been computed as of this push.

## Entry 5: Stage 8 criteria (v1, v2) and test results

| Item | Value |
|---|---|
| Commit | `e1efada749494f6098f5b1d26ec0d6d2980aa5ff` |
| `criteria/stage8_criteria_v1.md` sha256 | `5d51a3ae5f0a8c663c6a135ed37ad791791477e0e7cbc847f9bf76ea7f4b50fa` (local hash log 2026-12-10T11:10:10Z) |
| `criteria/stage8_criteria.md` (v2) sha256 | `7f871e77e545c81b5bafeb3902328ceb0aa6fd21b9d2117c47d6fc4674f2ba87` (local hash log 11:12:36Z); GitHub's copy at this commit hashes to the same value |
| GitHub-side push time | **2026-12-10T11:22:01Z**: repository activity API, `activity_type: push`, `ref: refs/heads/main`, `after: e1efada7…`, activity id 54042861485 |

Both criteria versions were hashed locally before any Stage 8 computation, but pushed together with the results.
GitHub's time proves only that they existed by 11:22:01Z. Their pre-result status rests on the local hash log, as for
Amendment 1.

## Entry 6: Stage 10 criteria and strata results

| Item | Value |
|---|---|
| Commit | `c02d635a4c52d2863029d89e60c6f54851f2c9f4` |
| `criteria/stage10_criteria.md` sha256 | `e313435bab2d34cd426a4134d1061c69071da0e24f3035b688e63ebe4329efec` (local hash log 2026-12-10T22:50:11Z); GitHub's copy at this commit hashes to the same value |
| GitHub-side push time | **2026-12-11T01:54:25Z**: repository activity API, `activity_type: push`, `ref: refs/heads/main`, `after: c02d635a…`, activity id 54153945359 |

The criteria were hashed locally about three hours before any Stage 10 computation, but pushed together with the
results. GitHub's time proves only that they existed by 01:54:25Z. Their pre-result status rests on the local hash
log, as for Entries 2 and 5.

## Entry 7: Stage 11 criteria and cost results

| Item | Value |
|---|---|
| Commit | `d56c1cddcda50e81180685ff090936ba7f049439` |
| `criteria/stage11_criteria.md` sha256 | `5f8009e0e9859883e060dc892f407439a04f550cb92e4cc91994506200c770e3` (local hash log 2026-12-11T01:57:02Z); GitHub's copy at this commit hashes to the same value |
| GitHub-side push time | **2026-12-12T11:11:18Z**: repository activity API, `activity_type: push`, `ref: refs/heads/main`, `after: d56c1cdd…`, activity id 54361085087 |

The criteria were hashed locally before any timing, including the discarded run, but pushed together with the
results. GitHub's time proves only that they existed by 11:11:18Z. Their pre-timing status rests on the local hash
log, as for Entries 2, 5 and 6.

## Entry 8: write-up commit and tag v1.0

| Item | Value |
|---|---|
| Commit | `8ba3345059fae42fe11599050b77faa8ef7f49c2` (README, requirements, Stage 3 hole summary, notes, licences, stage logs) |
| GitHub-side push time | **2026-12-12T12:35:56Z**: repository activity API, `activity_type: push`, `ref: refs/heads/main`, `after: 8ba33450…`, activity id 54368444823 |
| Annotated tag | `v1.0`, "Write-up complete" (tag object `1036527669330623b47455a952c92f14a3019ce8`, points at the commit above; confirmed on GitHub via the git refs API) |
| Tag push time | the activity API lists no tag events, so the repository's `pushed_at` after the tag push is the record: 2026-12-12T12:36:00Z (as for `prereg-v1` in entry 1) |
| README check at this commit | GitHub's rendered README has 11 tables, matching the 11 in the source, and no unrendered table rows; every repository file the README names (37 paths) exists at this commit |

This entry is committed separately, after the commit it records.
