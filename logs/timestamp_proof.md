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
