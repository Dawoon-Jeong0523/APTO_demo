# APTO Technology Investment Studio

[Open the live trade demo](https://dawoon-jeong0523.github.io/APTO_demo/) · [Download the standalone HTML](https://github.com/Dawoon-Jeong0523/APTO_demo/raw/gh-pages/index.html)

The web demo uses synthetic data. Select Korea, HS 903141 and 2029. Choose **Joint** to compare both trade changes with the baseline, then switch between **Incoming** and **Outgoing** to follow the supplier links.

This branch studies five-year export and import paths for one HS6 product and the directed supplier relationships implied by the two margins. The three views use the same year, product and focal economy.

**Offline workshop.** Open [index.html](index.html) directly in a browser. The file is self-contained and includes synthetic examples only. The [source preview](websrc/preview.html) uses neighboring files. The clean Slurm build reproduced the candidate byte for byte. The synthetic browser review passed on Firefox 78.9, including both screen sizes, all four paths, panel visibility, reset and offline loading.

**Research status.** The full run passed all 16 analytical stages and 12 offline browser checks. The concentrated trade cases passed the numerical tests. The private build covers 103 product codes and 228 economies. Only two country–product pairs have precomputed alternative paths. The repository workshop contains no private trade records or empirical estimates. No deployment is part of this branch.

**Forecast interpretation.** In the held-out 2023 and 2024 comparisons, persistence matched or improved on average trade forecast errors at one, three and five years. It also gave lower average directed-edge errors at every tested horizon. Use the network to explore conditional changes. Five-year probabilities are uncalibrated.

## Working with the preview

1. Start with Korea, HS 903141 and the US and Japan panels. Switch between dollars and RCA. Each chart keeps the observation boundary fixed. Panel visibility only affects the display.
2. Set the first year and percentage-point or dollar adjustment separately for exports and imports. Try B, X, M and J. The fixed-world experiment redistributes the offset. The flexible-world experiment allows the total to change.
3. Compare a future baseline with the observed network. Switch to the alternative in that same future year. Select a supplier or customer to inspect its contribution and the rest of the basket. Check for no change and for a change of role without a change in suppliers.
4. Reset the session. No network calls, credentials, live forecasting service or external submission are required.

The interactive fixture uses invented levels, weights, thresholds and a constant synthetic remainder. No fixture represents a country's measured trade. The private package uses the full merchandise matrices and bilateral data. It permits only the generated experiments. Empirical uncertainty is withheld when unsupported. The earlier entry, budget and technology examples remain available in the historical base commit.

## Reproducing the research

[Study guide](trade/README.md) · [Analysis configuration](trade/config.json) · [Table keys](trade/TABLES.md)

From an authorized login shell, set `EC_ROOT` to the read-only research root and `RUN_HOME` to a private directory outside Git. Set `STUDY_PYTHON` and `STUDY_NODE` to the absolute paths of the Python and Node executables if they are not on PATH. Submit with `WAIT_FOR_JOB=1 bash trade/run.sh full`. Use `smoke` for the first real case and `resume` after an interrupted run.

The batch job rebuilds the old and new applications in separate clean directories. It runs the archived Node and Python tests and the new accounting, scenario and offline browser checks. A candidate in `$RUN_HOME/release/index.html` contains only the teaching data. The empirical file in `$RUN_HOME/full/private/index.html` is restricted to the analysis environment.

The [original technical kit](docs/APTO_Midway_Build_EN/technical_appendix/README_EN.md) remains internal. The original workshop, deployment settings and published material are outside the scope of this change.
