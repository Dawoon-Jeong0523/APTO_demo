# Trade and supplier dependence

## Execution contract

The submission wrapper defaults to the pi-jevans account, the jevans CPU partition and the jevans QoS, matching the V202601 research jobs. The corresponding environment variables are STUDY_ACCOUNT, STUDY_PARTITION and STUDY_QOS. The allocation requests ten CPU cores, 72 GB and up to 24 hours. In the evaluated run, 18 minutes and 42 seconds elapsed from submission through the final browser checks. Queue delay and file-system load can change this time.

Use Python 3.11 with NumPy, SciPy, pandas and PyArrow, Node 18 or newer, Firefox with Marionette, Bash and Git. An accessible Python virtual environment and a local Node binary suffice. A separate directory is needed for each study run. Keep private artifacts, shell transcripts, raw observations and credentials out of the checkout.

```bash
export EC_ROOT="/path/to/read-only/research"
export RUN_HOME="/path/to/private/run"
export STUDY_PYTHON="$(command -v python3)"
export STUDY_NODE="$(command -v node)"
export WAIT_FOR_JOB=1
bash trade/run.sh full
```

The source and fixture tests run inside the allocation. A browser failure is recorded separately so independent analytical stages can finish. Any failed browser check still fails the overall job and blocks release. The batch script materializes only Git-tracked source and test fixtures. An immutable base hash pins the prior workshop. The job first runs `smoke` with the complete basket and all trading partners. Its empirical display contains Korea and 903141. The `full` phase adds the remaining display products and the Japanese memory-chip case. Both phases use the same scientific design. `resume` reuses validated stages for the same commit and input hashes. Use a fresh run directory if inputs or code have changed. Confirm the job state with the recorded job ID, Slurm accounting and both browser logs. Do not infer success from a directory's existence.

The allocation runs the existing checks alongside the new accounting tests.

```bash
python3 -B websrc/build.py
node websrc/model.test.cjs
(cd websrc && python3 -B -m unittest -v test_forecast)
node websrc/trade.test.cjs
python3 -B -m unittest discover -s trade -p 'test_*.py' -v
```

To recreate the case summaries inside an allocation with the same environment, set `TRADE_OUT="$RUN_HOME/full"` and `STUDY_MODE=full` and run `python3 -B trade/review.py`. Preserve all source folders. Job logs and private output belong under the run root.

With `WAIT_FOR_JOB=0` the terminal prints a job ID and returns. Inspect `$RUN_HOME/logs/JOB_ID.log` for that ID and check the job field in each validation manifest. Each stage starts with a false pass flag. A missing end timestamp and no error indicate that no result has been recorded for the stage yet. The offline builder writes the HTML file near the end of the stage. The batch prints its completion line only after the browser checks. Verify the scheduler exit code separately with Slurm accounting.

## Measures and timing

- V202501 was released on 30 January 2025 and covers 2007–2023. Its archived annual matrix writer used six significant digits in thousands of dollars. Stage 01 multiplied by 1,000 and kept the field name `exports` on the import side too. The pipeline independently accumulates supplier and destination totals from BACI `i,j,k,v`. It records rounding differences before using the archived matrices for replication only.
- V202601 was released on 22 January 2026 and covers 2007–2024. The target years are 2025–2029. The first year is a nowcast at the information cutoff. Historical folds simulate the same observation lag using revised records. They do not establish the accuracy available from the original real-time vintages.
- HS identifiers retain six characters. The country crosswalk explicitly handles 490, 516 and 711. Domestic rows and unmapped residual groupings are counted separately. The all-merchandise calculation uses every economy in the common matrix universe. A zero on observed support denotes no recorded flow. A suppressed observation cannot be separately identified in BACI. A missing reporting history, a zero denominator or a missing density has its own support treatment.
- Binary specialization uses strict RCA above 1. Density uses contemporaneous co-specialization divided by the larger ubiquity, excluding self-links over all 5,047 headings. A role requires positive trade in both directions in each of the preceding two years and current eligibility on both sides. Each side needs at least USD 1 billion and one specialization. Current product trade must be observed.
- Stable supply and need require two out of three years. The threshold is the lower quartile of supplier densities, falling back below five suppliers to the pooled first-entry densities. The pool includes all goods with three preceding non-specializations at and before the base year and specialization three years later, using eligible base years and observable endpoints. Only completed events enter. The 2009–2011 archival extension uses the first 2012 fallback. This exception stays out of rolling predictions.
- Main Figure 2 aggregates ineligible exporters under Other. The full forecast retains these exporters individually. The archived comparison separately groups them to validate the archive. Exposure divides each locked good's actual import shares by 103. Zero current imports imply unallocated mass. No normalization of a short list is performed. An activity dependency graph is a separate object.

## Estimation and validation

The direct horizon models pool country and product histories and predict differences scaled by past level and market size. The response is winsorized within the training fold at its 99.5th percentile. Ridge predictions are transformed back to levels and clipped at zero. There is no logarithmic target or retransformation. This approach can overpredict small positive entries. Inspect the zero segment and event counts. A damped five-year trend halves the compound growth rate and clips the annual result to ±10%. Its undefined-ratio fallback is zero growth.

Own history includes level, presence, momentum, volatility, participation and RCA. Cross-flow variants add lagged trade in the opposite direction and a partially pooled product slope. Imports also use lagged domestic specialization and neighborhood density. Partner variants add concentration, other-market growth, observed partner counts, persistence and lag-weighted partner trends. Export partner models include lagged production density. The non-basket path is a fixed sensitivity, retained at the origin at country–HS6 resolution. No research-to-dollar multiplier is assumed. External science and patent extensions remain deferred until the primary design passes validation.

Forecasts start at expanding origins in 2015. No fit uses labels beyond its origin. Development scores available through the earlier of that origin or 2022 select directions independently. A more complex option needs at least two earlier folds, 2% lower mean absolute error and a majority of fold wins. With fewer observations persistence remains the default. The final 2023 and 2024 targets are held out from selection. Accumulated historical records at the next origin can enter refitting. The trade tables retain dollar MAE, signed bias, WAPE, equal-country and equal-product averages, interval width and coverage, before and after balancing. Comparisons use common observed country support. Trade-size groups use the origin.

Baseline balancing projects independent dollar predictions onto feasible nonnegative margins using estimated inverse error variances. A pooled earlier squared scaled-error estimate is multiplied by current squared scale, with a 0.0025 relative variance floor and a one-dollar-squared minimum. With no prior fold the scale alone supplies initial weights. A separate proportional adjustment is reported. With no domestic links the singleton capacity constraint is Xᵢ + Mᵢ ≤ W. When one economy exceeds that capacity, its exports must exactly supply all other imports and its imports must exactly absorb all other exports at the optimum. The flexible-world fit solves these two disjoint weighted projections. With a fixed total, bisection finds the optimal split between these two amounts. Both methods keep the focal pins and impose the same accounting checks. IPF weights use a two-year half-life within the selected window plus a 3.5% independence component to permit new partners. A last-year prior provides a sensitivity. The 5-cent absolute check applies to each row and column. The alternative pins the focal pair and keeps other products on their original paths. Fixed-world pins exceeding the total are rejected.

Forecast network tests compare adaptive allocation, a lagged prior, unchanged shares and unchanged edges. Diagnostic substitutions with realized margins or realized shares are separate. Edge errors use common role support including zero edges or the union of positive links. Supplier and destination errors use total variation. The scored universe and positive counts accompany transition tests. Bands use earlier scaled absolute errors. Paired residual blocks retain contemporaneous X and M, market and multi-year correlation. The full run requests 40 draws from only three available five-year development blocks, reusing identical blocks exactly. Their 5th and 95th percentiles are sensitivity summaries. The evidence does not support calibrated edge probabilities. At each held-out origin the calibration table uses all distinct eligible error blocks completed at that date. It records unavailable coverage for horizons without at least two blocks and evaluates lock-in transitions separately.

The private interface enables precomputed B/X/M/J paths for KR 903141 and JP 854232, both world assumptions and three partner windows. Its two reviewed profiles are +5 and +3 percentage points or +10 and −10 USD million, beginning in year two. An infeasible dollar profile is omitted. Remaining country–product selections expose their baseline only. There is no interpolation between roles. The fixture offers continuous inputs, eight artificial economies and three product labels. Its fixed background, teaching density and simple weights are deliberately independent of the private estimates.

## Release checklist

The job writes the reviewed candidate outside Git. Inspect the clean rebuild, audit and browser logs before staging the new root `index.html`. Only the synthetic candidate belongs in Git. Check the staged paths and secrets, confirm repository ownership and private visibility, inspect deployment triggers and compare local and remote commit SHAs after an ordinary feature-branch push. Never merge or deploy as part of this run.
