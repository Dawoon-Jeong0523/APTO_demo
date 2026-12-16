# Build the APTO Technology Investment Studio on Midway

Act as the lead research software engineer and interaction designer for an NSF APTO convening. Implement a working English-language demonstration inside `/project/jevans/Dawoon/APTO_tool`. Inspect what is already there, build the application, exercise it, fix defects and leave a reproducible handoff. A plan, wireframes or an unexecuted notebook alone do not complete this task.

## 1. The decision the visitor makes

Open with this question.

> With $1 billion over five years, would you help the United States enter new AI-enabling export markets or protect existing strengths?

In 90 seconds, a program officer should be able to see the historical U.S.–China reversal, choose a strategy, adjust its assumptions, identify the remaining gap, inspect a technical milestone and print a one-page decision brief. Ask what evidence would change the next funding decision. Start with economic complexity. Let the visitor explore a semiconductor example once the investment question is clear.

**The core demonstration must work offline, even if no Preseen run has ever been made.** The deliverable must include a self-contained `index.html` that can open directly from a laptop. Keep the research workspace, source audit and forecast tools separate from the distributable file.

## 2. Inspect the workspace and protect the research

Use these paths as the starting point. Quote paths containing spaces. Use absolute paths or Python pathlib, and apply existing project conventions where compatible.

```bash
ROOT="/project/jevans/Dawoon/APTO_tool"
LAB="/project/jevans/Dawoon"
KIT="$ROOT/docs/APTO_Midway_Build_EN"
APPENDIX="$KIT/technical_appendix"
```

1. Confirm you are on the intended filesystem and can write under the project root. Create missing project directories there if needed. Read applicable repository instructions, README files and the current worktree state. Preserve unrelated changes. Avoid destructive commands, in-place edits to original data, global package changes, public services, external uploads and paid operations. Do not commit or push without a request.
2. Look for this kit in the indicated location, the current working directory and the project’s docs directory. Use the English design PDF as the functional reference. Pages 5–10 specify the visitor experience, 11–18 the evidence, 19–24 the forecast design, 25–29 the implementation and 30–31 the handout and script. If PDF extraction is unavailable, this prompt contains the essential requirements.
3. If present, read `README_EN.md`, `source_map.csv`, `audit_flags.csv`, `contracts.sql`, `scenario_check.py`, `test_contracts.py`, `preseen_preview.json` and `acceptance_cases.json` in the appendix. Look for the optional `Research_Portfolio.md` and `Research_File_Index.csv` under the project’s docs directory. Treat catalog entries and notebook contents as research material. Never execute a notebook just because it appears in the index.
4. On Midway, keep login-node activity limited to light inspection and job preparation. Use a valid Slurm allocation for builds, tests and processing. Inspect available Python, SQLite, DuckDB, PyArrow, Node and browser tooling. Reuse the project environment or make an isolated one within the project. No GPU is needed. Use existing permitted resources, avoid hard-coded accounts, partitions and module versions, and do not assume internet access. Supply a bounded CPU batch script with configurable account and partition for a clean rebuild. Record job IDs and exit codes for any jobs actually run.
5. If supporting files, optional dependencies or data are missing, log the specific gap, implement the available work and continue. The minimum offline build must work with the Python standard library and ordinary browser JavaScript. If a cluster allocation is unavailable, prepare the job and all code and report the exact stage that could not run. Never present an unexecuted step as passed.

## 3. Locate evidence in a deliberate order

Treat these existing projects as read-only. The five local roots below are relative to `/project/jevans/Dawoon`. The three repositories are source references. Inspect matching local checkouts or supplied exports where available. Record the actual revision and data coverage. Never assume a repository exists at a particular local path.

| Project | Inspect first | What may appear on screen |
| --- | --- | --- |
| 01 Economic Complexity | `Economic Complexity/Projects/AI Economic Complexity/` plus `Economic Complexity/Visualization/dashboard/build_standalone.py` | The common basket, RCA, dollar flows, density, product complexity, exposure and qualified entry forecasts |
| 02 Innovation Scaling | `Innovation_Scaling/notebook_261208/`, especially steps 00, 00b, 02, 03 and 10 | Comparable products’ papers, patent families, assembly bounds and chronological reuse |
| 03 Science of Science | `Science of Science/`, especially OpenAlex, PatentView and PPP | Publication, filing and public dates, field and year normalization, valid citation links |
| 04 SciTech | `SciTech/notebook/` and replication outputs | Matched discoveries, paper improbability and patterns of scientific versus technological uptake |
| 05 Function embedding | `Function embedding/notebook/`, product pairs and postprocessing | Reviewed functional substitutes and supporting patents under matched operating conditions |
| 06 Semiconductor networks | `Dawoon-Jeong0523/Phylogenetic_network_semiconductor` at 06aaec2bdd32 | Family ancestry, first adoption, subsequent within-family reuse and spread to descendants |
| 07 Semiconductor Data | `Dawoon-Jeong0523/Semiconductor_Data` at 6eae99498599 | Catalog subcategories, part identifiers, units, specifications and coverage |
| 08 APTO replication | `kenmham/apto-semiconductors-replication` at 7f5690a92137 | Eligible performance frontiers, historical jumps and evaluation targets |

The requested `RP` folder falls outside the indexed portfolio. Record its availability separately. Exclude it from semiconductor estimates until its population and links are validated.

Start with the basket candidate `Economic Complexity/Projects/AI Economic Complexity/Data/reference/ai_product_catalog_hs07.csv`. In the same project, inspect `notebooks/01_ai_enabling_trade_rca.ipynb`, `01a_import_trade_rca.ipynb`, `figure3_diversification_v2.ipynb`, `main_figures_storyline.ipynb` and `part1` through `part4` source cells for output paths. Check `Data/processed/`, `Results/` and the versions used for figures. Prefer small existing derived tables. Read headers, schema metadata, samples and code before expensive scans. A filename in `file_mention_only` may be an input, output or stale reference.

Write an internal source audit with project, path, version, role, unit of observation, keys, years, schema, exclusions, validation state, rights and next action. Start with phase 1 of the source map. Keep flagged items out of active calculations. Never make a recursive copy of laboratory folders or expose the audit to a booth visitor.

## 4. Build a reproducible data layer

Create two explicit modes with separate output directories.

- **Workshop** must always build locally. Use only the two reported historical comparisons below and explicitly hypothetical future assumptions. Label the source “APTO team presentation, Dec 1, 2026, slides 3 and 5–6. Reported counts, pending local replication.” Mark the output for rehearsal until cleared. If microdata are missing, allow count-based exploration and a separate technical example. Do not generate fictional 103-code portfolios, simulated country histories or model scores.
- **Verified** must read a validated, versioned local snapshot. Require a unique basket of 103 HS 2007 six-digit strings, documented releases, a passed trade audit and explicit booth clearance. If blocked, preserve the last approved release, write actionable reasons and return a failure for the verified build. Never silently fall back to workshop output under a verified label.

Use BACI V202501 with 2007–2023 as the replication target. V202601 through 2024 is a separate comparison. Keep HS revisions, trade directions and releases distinct. Normalize thousands of dollars exactly once. Preserve leading zeros and source country strings such as NA, then map to canonical ISO3 with an explicit crosswalk. Distinguish missing, observed zero and an undefined denominator.

For a country c, good g and year t, compute export RCA against all merchandise before selecting the AI basket.

```text
RCA(c,g,t) = [exports(c,g,t) / exports(c,all,t)] /
             [exports(world,g,t) / exports(world,all,t)]
breadth(c,t) = count of distinct basket goods with RCA(c,g,t) > 1
```

For imports, recompute all four components using the import flow. Expose missing coverage. Compute world shares on the same universe as the displayed measure. Aggregate country totals before attaching papers or products. Validate many-to-many mappings by date, revision, source and reviewer. Only reviewed direct links may support attribution. A product linked to a code does not inherit the code’s entire dollar value. Keep complementary components separate and put unreviewed candidates in the research interface.

| Historical replication target | United States | China | U.S. minus China |
| --- | ---: | ---: | ---: |
| 2007 | 74 | 44 | +30 |
| 2023 | 53 | 66 | −13 |

Investigate discrepancies by release, code, country coverage, flow, threshold and denominator. Save the discrepancy table. Never tune the code to force these values. Preserve a manifest with inputs and hashes, data and knowledge dates, code revision, transformation versions, counts by stage, units, validation results, permitted uses and generation time in UTC. Publish a complete snapshot atomically. Support a deterministic content hash that excludes volatile run timestamps.

## 5. Build the five visitor screens

Use clear English, a compact title bar, persistent country and year context, direct chart labels and a visible reset button. Use the design’s navy, deep green and rust palette with readable contrast. Mark the selected plan and differentiate categories by labels as well as color. Optimize for a 1366 × 768 laptop and a larger display. Support keyboard navigation, visible focus, number inputs alongside sliders, reduced motion and a readable narrow layout. Every control must work or explain why the relevant information is unavailable.

### Screen 1. Compare countries

Default to USA versus CHN, 2023, export breadth. Show aligned horizontal bars on the same 0–103 scale. In one glance communicate “53 vs 66”, “13 to tie” and “14 to lead” under unchanged counts. Let the visitor switch to 2007 and back. Present the historical year, release and the definition of RCA next to the chart. Offer export value and import exposure only with sufficient data. A flow or country change must invalidate stale selections, results and legends. The proposal horizon is separate from the observation year.

### Screen 2. Choose an opportunity

With confirmed item-level data, use a common layout for the 103 goods in both countries. Indicate shared, U.S.-only, China-only, neither and missing. Let users search names or HS6 codes, inspect why a good qualifies and add it once. Offer up to three eligible entry, retention or sourcing candidates, with transparent ranking criteria. An RCA at or below 1 for one year alone cannot establish entry eligibility. Never invent exit risk.

Use Model M only for matching country–good events, the correct three-year prior history, sample and forecast years. Validate nonnegative probabilities summing to one. Distinguish no entry, temporary entry and sustained entry. Entry probability is the sum of the latter two. Validate the 2023 forecast table against the source definition, including 2026–2028 for sustained entry. Keep the four-state joint export/import study separate. Do not interpret expected entries as net changes in national breadth. Without item-level data, substitute a useful choice of entry versus retention with editable counts and explain why individual goods are unavailable.

### Screen 3. Compare two investment plans

Show the reference path beside two editable alternatives. Give each plan $1,000 million over five years. The table uses millions of dollars.

| Activity | A. Entry | B. Retention |
| --- | ---: | ---: |
| Basic and applied research | 450 | 200 |
| Prototypes and demonstrations | 350 | 250 |
| Process improvement | 100 | 350 |
| Workforce training | 100 | 200 |

Show allocated funds and the balance live. Block negative or overspent allocations. Underallocation leaves a visible balance. **Changing money alone must never change the number of goods or any forecast probability.** Use a separate section titled “What outcomes would this investment need to deliver?” Visitors set assumptions there. Label every result as conditional.

Use the following editable default for 2035. The U.S. starts with 53, China with 66. China’s assumed net change is +3. The U.S. loses 4 and gains 6 even without the program. Plan A adds 3 entries and avoids 0 losses. Plan B adds 1 entry and avoids 2 losses.

```text
rival_final = rival_start + rival_net_change
retained = own_start - reference_losses + prevented_exits
new = reference_entries + extra_entries
own_final = retained + new
needed_to_tie = max(0, rival_final - own_final)
needed_to_lead = max(0, rival_final + 1 - own_final)
```

If the rival holds all 103, mark a strict lead unattainable and set the lead target and shortfall to null. Use integer counts. Keep the rival within the basket and losses within starting holdings. Only assumed losses may be prevented. Reference and extra entries must be distinct and initially unheld. In item mode compute from disjoint sets and reject conflicting assignments. Never derive product composition, complexity or supply effects from aggregate counts alone.

Draw labeled stacked bars for retained, new and remaining goods. Handle totals above the target without clipping. Explain why equal totals can imply different technical risks. A tie still requires one more good to lead. In dollar mode, the annual growth rate to tie is `(target_value / starting_value) ** (1 / years) - 1` for a positive start and duration and nonnegative target. Label the $100 billion to $150 billion over 12 years example hypothetical.

### Screen 4. Inspect a technology and define the next milestone

Give the selected good a short evidence view with the function, operating constraints, what has been observed, what remains uncertain and a decision-changing milestone. Each claim needs a source, release date where known, scope and limitation. Do not imply a product-to-HS link that has not been reviewed. When a mapping is unavailable, offer an explicitly separate technology example.

Implement the optical transceiver example even with no product data. Fix the rate at **800 Gbps** and let visitors compare **2 km and 10 km**. Ask whether independent evidence of a specified prototype passing the chosen reach test will be public by December 31, 2028. Update the question as the reach changes. Mark the question incomplete until the prototype, fiber, allowable error rate, independent test method and public resolution source are fixed. Recompute catalog matches only from a compatible release. Zero matches cannot establish technical impossibility.

For a historical performance example, check FPGA logic cell count against Project 08’s eligible metrics. If absent, allow another verified capability and explain the substitution. Use positive observations, at least 40 per eligible year and at least eight eligible years. Show the median, annual P99 and running maximum for higher-is-better metrics. For lower-is-better metrics, use P01 and the running minimum. A jump requires a direction-adjusted base-10 log frontier gain strictly greater than 0.10. Leave the initial year unscored. Missing years stay unresolved. Keep a single-record improvement separate from a percentile jump. Without eligible data, use a clearly labeled arithmetic illustration comparing 100 → 125 and 100 → 130.

Expose supporting research only where relevant. Distinguish an inferred lineage from proven transmission, paper citations from paired discoveries and functional similarity from verified substitutability. Show medians, sample sizes, ranges and missingness for matched knowledge inputs. An assembly join is a computational measure. Do not translate it into new papers, patents, people, R&D dollars, jobs or returns without a separately validated model. Do not convert an improvement in one device into a national export gain.

### Screen 5. Review forecasts and make a decision

Show one precise question, its information cutoff, horizon, resolution source, tie and missing-data rules, and what evidence could change the answer. Offer the national 2035 question and the selected technology question. Always retain the visitor’s chosen objective, assumptions and milestone in the brief.

| Arm | Relevant information |
| --- | --- |
| M | Validated local country–good entry forecast for its own event and horizon |
| H | Validated historical frontier baseline for the same performance jump |
| P0 | Common binary question with resolution rules only |
| P1 | Identical question plus approved trade or performance history |
| P2 | Identical P1 history in the same order plus qualified research evidence |

M and H do not supply a 2035 national probability. A and B are policy options. P0, P1 and P2 are information conditions. Switching A to B cannot change an unconditional forecast. A changed policy condition, performance threshold or deadline defines a different event. Avoid estimates of “years gained” until a validated joint entry and exit model exists.

For missing forecasts, display a status such as “Not run”, “Awaiting review” or “Insufficient research evidence” with a reason. A pending probability is null. Show the difference between reviewed P2 and P1 in percentage points only when the event, cutoff, snapshot and settings match. A change in probability does not demonstrate better accuracy. Use Brier scores on common resolved events after outcomes become available. Separate retrospective replay from prospective tests.

Add a print view and an explicit “Save brief” or “Print to PDF” action. Produce one US Letter page with the objective, data year and status, reference and both alternatives, budget balance, shortfall, selected milestone, forecast status, sources, limitations and the visitor’s answer to “What would change your mind?” Show a concise explanation of where the numbers come from. Keep edits in memory. Reset must clear prior inputs, notes, filters, cached questions, temporary download links and selections. No telemetry.

## 6. Implement a future Preseen connection without sending data

Build a separate, local research command for preview and a second command for importing an offline sample response. Deliver runnable code and tests for these commands. Keep outbound networking disabled. Do not call Preseen, request an API key, upload source material, create billable jobs or place credentials in the browser.

- A versioned event records a stable ID, type, subject, cutoff, target end, resolution date, criterion, source, data version and optional policy condition. A run records arm, replicate, model settings, input hash, task and question IDs, status and review state. Adapt the appendix schema in a fresh local test database. Enforce foreign keys and application checks. Keep restricted source fields outside the booth.
- Build previews from an allowlist. Show internal inclusion and exclusion reasons separately from the prospective API body. P0 omits context. P1 adds relevant approved history. P2 requires all P1 evidence unchanged and at least one independently cleared research item. Reject unknown release dates, post-cutoff material, expired or revoked permissions, mismatched subjects, duplicates and private data. Include limitations and opposing findings. No internal paths, author contact details or raw unpublished text may enter an outbound body. Do not include a model probability in the first evidence experiment.
- Treat the sample preview as blocked. It is a review draft, never a ready-to-send payload. If blocked, return the reasons with an empty dispatch list. An actual packet would contain a binary question with title, description and resolution criteria, plus optional text notes. Produce separate question identities for independent arms and replicates. Preserve identical request bytes and the same idempotency key for a retry of one logical run.
- Implement a mock transport and normalized response parser with synthetic fixtures confined to tests. Validate identifiers, hashes, version, probability units and range, timestamps, status and evidence. A finalized forecast requires a matching task and question, completed status, explicit partial=false, a valid probability and independent review. Quarantine incomplete, ambiguous, mismatched, duplicate or stale responses. Accept a genuine probability of zero. Never turn a missing value into zero. Keep raw responses private. Publishing to the booth requires a separate reviewed export.
- Document the future boundary. Midway builds reviewed evidence. A separately authorized connected worker revalidates permissions, the exact body, usage limits and cost, then submits and polls. It returns a receipt and the original response for verification. Check the current [API reference](https://preseen.com/api/external/docs/) and [operations guide](https://preseen.com/api/external/docs/guides/) before enabling a live worker. No booth action may submit a forecast.

## 7. Build, verify and hand off

Prefer a small Python builder and local HTML, CSS, JavaScript and SVG. Reuse compatible existing code. Inline sanitized, compact data in the standalone HTML. Avoid runtime fetches, external fonts, CDNs, remote assets, service dependencies and file-origin restrictions. Insert notes and research strings as text. Test escaping for HTML and inline JSON. A browser must never have direct access to research directories.

Organize code under `config/`, `src/adapters/`, `src/scenarios/`, `src/context/`, `dashboard/`, `tests/` and `slurm/`. Keep internal state under `data/snapshots/`, `registry/`, `exchange/` and `reports/`. Adapt to the existing structure if needed. Use one shared set of test vectors across the Python calculations and the calculations that run in the browser. Do not maintain unexplained divergent formulas.

Provide the following runnable interface from the project root, or compatible wrappers around existing commands. The examples specify the interface to create.

```bash
python3 -B -m apto audit
python3 -B -m apto build --mode workshop
python3 -B -m apto validate --mode workshop
python3 -B -m apto preview --event national-2035 --arm P1
python3 -B -m apto import-response --fixture partial --dry-run
python3 -B -m unittest discover -s tests -v
python3 -B -m apto build --mode verified
python3 -B -m apto validate --mode verified
```

Use a root-level module or documented environment setup so these commands work after extraction. Use `national-2035` as a CLI alias for the internally versioned national event. The preview and partial-fixture commands must report a blocked or held outcome. Test them explicitly. An unavailable verified snapshot must yield a clear diagnostic. Do not suppress a failing quality check. Run workshop checks independently of verified mode.

### Required acceptance cases

| Case | Expected behavior |
| --- | --- |
| 2023 with unchanged counts | 53 versus 66, 13 to tie, 14 to lead |
| China gains 3 and the U.S. loses 4, no new entries | 49 retained, 69 for China, 21 required to lead |
| Reference adds 6 | U.S. total 55, 15 more to lead |
| A adds 3 beyond reference | 49 retained plus 9 new equals 58, 11 to tie and 12 to lead |
| B prevents 2 losses and adds 1 | 51 retained plus 7 new equals 58, same 12 to lead |
| Lower A research by $50 million only | Balance rises by $50 million. Trade and forecast results remain unchanged. |
| Tie, existing lead, comparator at 103 | Respectively 1, 0 and unattainable |
| Impossible cohort, conflicting goods or overspend | Show a useful validation message and prevent confirmation |
| RCA exactly 1, missing and observed zero | Three distinct data states. None may be marked specialized. |
| Ten products link to one HS6 | Trade totals and number of goods stay unchanged |
| Gain exactly 0.10, or 39 positive observations | No jump at the threshold. A year with 39 observations is unscored. |
| New cutoff, subject or event | Clear stale forecast results and recompute evidence eligibility |
| P2 missing research, revoked consent, wrong task or partial response | Block or quarantine, with no published probability |
| Network disabled, fresh session and reset | Offline navigation and one-page brief work. No visitor data carry over. |

If the appendix is present, run its tests as well, including `python3 -B check_cases.py` in that directory. For each scenario in `acceptance_cases.json`, overlay its override fields on the defaults. Use the resulting inputs in both Python and browser tests. Test a deliberately missing or failed verified build and confirm the previous release is intact. Verify the exact packaged HTML from a local file with the network disabled using available browser tooling. Exercise the five screens, edited inputs, a validation error, reset and print. Inspect screenshots and the printed page. Check the browser console and resource requests. If no browser is available, run the remaining checks, supply a portable browser test and mark browser verification pending. Record actual timings where possible. Target p95 over 30 runs of 3 seconds to open, 200 ms for slider updates and 1 second to open evidence. Do not claim unmeasured performance.

### Required outputs and final response

- Write `demo/workshop/index.html` and a portable workshop ZIP. If and only if the checks pass, also write `demo/verified/<snapshot_id>/index.html` and a separate cleared ZIP. Scan both for private paths, credentials, raw responses and unapproved records. Keep the source kit and internal reports outside the booth ZIP.
- Leave source code, reproducible commands, an environment description, job script, tests, source audit, validation report, a short English presenter guide and a sample one-page brief. Include screenshot and print evidence when available. Keep a release manifest with file hashes.
- Finish with exact absolute paths, the command to rebuild and verify, the file to copy to the booth laptop, the observed test results, what was reproduced from research data, what remains illustrative or blocked and the single most important next data check. Make it explicit whether the verified demo is ready for the booth. Report that no live forecast was submitted.

Build the working offline path first. Then connect each verified source you can reach and rerun the tests. Continue through packaging and the handoff within the stated scope.
