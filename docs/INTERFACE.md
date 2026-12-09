# Operations

| Operation | Additional request fields | Response |
|---|---|---|
| `open` | `subjects`, `cap` | Initial experiment revision and family state. |
| `offer` | `reports` (two report objects) | Revision with active/pending IDs and joint tail count. |
| `claim` | `id` | Pending report adoption or rejection. |
| `retire` | `id` | Updated active family. |
| `read` | `id` | Actual active certificate's observed statistic and tail counts. |
| `inspect` | None | Current revision, IDs and family occupancy. |
| `status` | `id` | Receipt's lifecycle and exact marginal evidence. |
| `source` | `id` | Original report differences and retained receipt, including retired reports. |
| `history` | Optional `after` (defaults -1), `limit` (defaults 20) | Revision page with fractional family coverage and cursor. |
| `audit` | Optional `after` (defaults -1), `limit` (defaults 128) | Global coverage and a page of covered assignment numbers and owners. |
| `lookup` | `ids` | Matching report states, including unknown IDs. |
| `prepare` | `id`, `before`, `after` | Paired report differences and observed total. |
| `describe` | `report` | Named differences and observed data summary. |
| `estimate` | `report` | Exact tail count, fraction and observed statistic. |
| `compare` | `reports` (two report objects) | Marginal, intersection and union counts. |
| `distribution` | `report` | Exact null statistic frequency table. |
| `assignments` | `report`, `indices` | Requested individual sign assignments and tail membership. |
| `percentile` | `report`, `percentile` | Empirical exact quantile and rank. |
| `experiment` | None | Registered subjects, assignment count and cap. |
| `merge` | `id`, `parts` | Merged disjoint report and source counts. |
| `joint_distribution` | `reports` (two objects) | Joint frequency table, exact covariance and tail counts. |
| `threshold_count` | `report`, `threshold` | Null statistic frequencies below, at, and above threshold. |
| `retirement_effect` | `id` | Read-only family occupancy if an active report were retired. |
| `close` | None | Last family state and retired IDs; end current experiment. |

All requests include `op`. State replies show revision, active and pending report IDs, family tail count, total assignments and allowed count. Rejected requests carry `error`, `message` and the current state when an experiment is open. The `history` and `audit` cursors become null at the end of their records. `prepare`, `merge` and analysis operations do not enter reports or mutate the family. `read` retrieves only active certificates; use `status` for pending or retired records.
