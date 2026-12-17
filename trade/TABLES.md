# Private output dictionary

Every phase has its own output root. The identity of a run includes the Git commit, subject configuration, source hashes, phase, Slurm job and random seed. Years are observed calendar years and forecast origins refer to the final observed year. Dollar amounts are nominal USD. All arrays use the country and HS6 order in the release-specific `inputs.json`. The ordered keys of `basket` determine the 103-product axis. The data are restricted.

| File under the phase root | Key and meaning |
|---|---|
| `V*/inputs.json` and `V*/YEAR.json` | Release and observation year. File hashes, release date, filters, unit rule, two-way aggregation differences and two-country spot checks. |
| `V*/YEAR.npz` | Year. Raw all-product X and M indexed by economy and HS6. F indexed by basket item, supplier and importer. Domestic rows are structural zeros. |
| `V*/activity_YEAR.npz` | Year. Specializations `b,c`, observation flags, eligibility, product support, two RCAs and all-product export density. |
| `V*/network_YEAR.npz` | Year. `L,known,support,supply,need,density` by product and importer, `threshold,fallback` by product, `E` by supplier and importer, `G,residual,unknown` by importer. |
| `V202501/replication.json` | Reference year, discrepancies against Part 2 or its early extension, role counts and maximum archived grouped-edge error. |
| `vintage.csv` | Year and trade side. Changes in total dollars, sum of absolute cell revisions and revised cell count. |
| `export_O_H.npz`, `import_O_H.npz` | Origin O, horizon H. Five raw prediction arrays in the order carry, trend, own, cross and partner. Also origin support and dollar scaling. |
| `pair_O_H.npz` | O and H. Selected raw point, reconciled point, proportional comparator, direction-specific model IDs, variances, number of available folds and baseline intervals. Flow axis is exports then imports. |
| `scores.csv` | Flow, origin, horizon, model, segment and phase. Measures on common support. The `selected` rows use the pair of independently selected models. |
| `events.csv`, `reconciliation.csv` | Flow, origin, horizon, and event where applicable. Growth, entry and contraction counts, eligible rows and adjustment costs. |
| `network_scores.csv`, `transitions.csv` | Origin, horizon, model, transition direction where applicable. Edge errors, weight distribution errors, G error, leader match or transition confusion counts. |
| `calibration.csv` | Historical origin, target, horizon, measure. Completed error blocks, coverage, width, comparable sample and reasons for missing coverage. |
| `CC_HS6/MARKET/margins.parquet` | Release, origin, market, scenario, flow, year, country and product. Observed origin level, raw and balanced baseline, J, change, RCAs, role eligibility, model and baseline bounds. |
| `CC_HS6/MARKET/PATHH.npz` | B/X/M/J and horizon. Full network, all roles, residuals, selected-product flows and shares. B compares to the observation. The other paths compare to the same-year B. Delta, role, mix, focus, remaining 102 goods, availability changes and sourcing sensitivity are separate. |
| `B*_bilateral.npz` and `interaction_*.npz` within a market | Baseline F, shares, contributions and four-path interaction terms. The invariant other 102 bilateral matrices are reused in every path. Recompute their contributions using that path's L. |
| `outlook.csv`, `checks.json` within a market | Horizon and path. Focal metrics, comparison reference, support gaps, residual maxima and count of edges sensitive to allocation. |
| `draws.json` and `blocks/ORIGIN_PATH.npz` | Sampled block years and one stored result per distinct paired block, case and market. Repeated draws reference the same block. E, L, G and both gross trade amounts use the same draw. |
| `case_history.csv`, `observed_need.csv` and `v2.csv` | Historical audit by release, economy, item and year. Observed need transitions and reference-only conditional growth paths have separate tables. |
| `block_ranges.csv`, `largest_incoming.csv` | Case, market, horizon, path and measure where applicable. Empirical ranges, deltas and largest incoming changes including product decomposition. |
| `validation.json`, `failures.log` | Stage status and timestamps, configuration, environment, file inventory and exceptions. A failed or unexecuted stage has no evidentiary status. |
| `report.html` and `private/index.html` | Local review and private offline build. `browser/browser.json` and screenshots record browser checks separately. |

**Tied incoming changes.** When every incoming delta is zero, there is no leading supplier. The raw maximum calculation returns the first country in array order in this case. Ignore the supplier identifier in these rows, including the matching range rows. The signed edge change and the underlying matrices remain valid. Read outgoing changes from the focal supplier row of the directed matrices.
