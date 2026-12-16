# APTO Technology Investment Studio developer appendix

16 December 2026

Use this appendix to check the research source map, reproduce the scenario arithmetic and test the proposed forecast ledger against synthetic data. The scripts run offline. They make no paid requests and never execute indexed notebooks.

**Keep this directory internal.** It contains laboratory file paths and a draft that has not been cleared for external use. Exclude it from the booth release and all requests sent to forecasting providers.

## 1. Check the package

The proposed project root is `/project/jevans/Dawoon/APTO_tool`. Place the extracted `APTO_Midway_Build_EN/` directory under its `docs/` directory. The package includes the following materials.

| Location inside the package | Purpose |
| --- | --- |
| `APTO_Midway_Build_Prompt_EN.md` | Instructions for the developer working on Midway |
| `APTO_Studio_Implementation_Design_EN.pdf` | Dashboard behavior, data contracts, forecast design and release criteria |
| `technical_appendix/` | This guide, source maps, checks, SQL and the offline forecast preview |

Run the checks from the directory that contains this guide. Use Python 3.9 or later with SQLite 3.37 or later. The SQL uses SQLite STRICT tables. No third-party Python packages are required.

```bash
cd /project/jevans/Dawoon/APTO_tool/docs/APTO_Midway_Build_EN/technical_appendix
python3 -c "import sqlite3, sys; print(sys.version, sqlite3.sqlite_version)"
python3 -B validate_sources.py
python3 -B scenario_check.py
python3 -B check_cases.py
python3 -B test_contracts.py -v
python3 -m json.tool preseen_preview.json
```

- The source check expects 72 selected paths across eight projects, five flagged records and 42 filename mentions. Its default mode checks the bundled CSVs. The optional checks below compare the original index or inspect local paths.
- The scenario check verifies the two portfolios, remaining budget, boundary cases and a hypothetical export growth calculation.
- Seven contract tests build fresh in-memory databases. Leave existing databases untouched.
- The final command validates JSON syntax and prints the draft locally. It does not submit a forecast.

## 2. Verify the research inputs on Midway

The original `Research_File_Index.csv` is optional and is distributed separately. If it sits in the project’s `docs/` directory, use the following commands from `technical_appendix/`. Replace the value of `INDEX` with the actual path if it is stored elsewhere.

```bash
INDEX="/project/jevans/Dawoon/APTO_tool/docs/Research_File_Index.csv"
python3 -B validate_sources.py --index "$INDEX"
python3 -B validate_sources.py --index "$INDEX" --local-root /project/jevans/Dawoon
```

To check local paths without the original index, run `python3 -B validate_sources.py --local-root /project/jevans/Dawoon`.

The reference index contains 1,499 data rows. Its SHA-256 digest is `5f1bf4af960b0434928dd5bbd4fa9109052f8294b4cc26ce95e66aae11629b0d`. A byte difference triggers a warning. The checker then compares the selected fields by row. Row 1 is the header. A revised index may need a new mapping even when a file still exists.

| File | How to use it |
| --- | --- |
| `source_map.csv` | Locate the source with `index_row`. Compare `project_id`, `relative_path` and `commit`. Read `use_en` for the proposed role and `verification_en` for the check to perform on the actual source. |
| `audit_flags.csv` | Follow `action_en` for three notebooks with saved error outputs, one empty file and one invalid JSON file. Recheck their current state before relying on them. |
| `validate_sources.py` | Check the selection, flags and path conventions. The optional index and filesystem checks are independent. |
| `contracts.sql` | Review 12 logical tables and nine SQLite triggers. Enable foreign keys on every connection. Reproduce applicable constraints in batch checks for analytical tables. |
| `test_contracts.py` | Check that valid synthetic records persist and that invalid cases fail. |
| `scenario_check.py` | Verify country-level calculations with aggregate counts and explicit assumptions. |
| `acceptance_cases.json` and `check_cases.py` | Use the 28 test vectors in both the Python and browser implementation. Run the checker to validate reference values. This does not test the future demo. |
| `preseen_preview.json` | Inspect the P1 draft, separating internal review notes from a possible future request body. |

Read both CSVs as UTF-8 with BOM and keep `project_id` as a two-character string. The `portfolio_section` column points to a section of the research portfolio guide. A value in `file_mention_only` records a filename mentioned in source code. Inspect the source to determine whether it is an input or an output, whether it exists and whether sharing is permitted.

The local check tests whether 50 selected paths exist within the specified root. Of those, 46 were parsed and four were indexed by path. The checker rejects paths that resolve outside that root. For the 22 GitHub entries it checks the recorded commit and URL format offline. It does not fetch repositories. Neither check establishes successful execution, output availability or replication of reported estimates.

## 3. Build and release a verified snapshot

| Phase | Selected paths | Exit criterion |
| --- | ---: | --- |
| 1 Verify inputs | 23 | Confirm vintages, trade codes, units, catalog versions and replication inputs. |
| 2 Build demo | 14 | Check visitor-facing aggregates and the eligibility rules for candidate goods. |
| 3 Extend evidence | 26 | Record sources, dates, permissions and counterevidence for technical links. |
| 4 Evaluate forecasts | 9 | Freeze events, horizons, comparators and a shared evaluation sample. |

Begin with the product list identified in section 4 of the research portfolio guide.

```text
/project/jevans/Dawoon/Economic Complexity/Projects/AI Economic Complexity/Data/reference/ai_product_catalog_hs07.csv
```

Confirm that the list contains 103 unique six-digit HS 2007 codes. Preserve leading zeros. Compute revealed comparative advantage (RCA) against all merchandise trade before filtering to the AI-enabling basket. Count a good only when its export RCA exceeds one. The historical checks are 74 US and 44 Chinese specializations in 2007, then 53 US and 66 Chinese specializations in 2023. If the counts differ, investigate the trade vintage, country and flow coverage, missing observations and threshold rule. Document discrepancies. Never force a match by adding exceptions.

Check coverage, identifiers, units and dates independently in the product catalog and the capability-frontier replication. Keep product improvements separate from national specialization counts. Even an approved crosswalk only establishes a relationship between a product and a trade category. RP is outside the current portfolio index and needs its own source review before integration.

### Release sequence

1. Write versioned Parquet files and a manifest to staging. Record input hashes, code versions, observation dates, availability dates, row counts, exclusions, classification revisions, validation results and the responsible reviewer.
2. Have the trade reviewer inspect aggregates by country, year and flow. Have the technical reviewer check catalog units, baseline years and eligible observations. Release each module only after checking its reference results.
3. Aggregate trade records at the goods level before retrieving many-to-many links for the detail view. Ten catalog listings linked to one specialized code still contribute one good.
4. Write the completion marker last. Switch the reader to the newly approved release only after all checks pass. Retain the previous approved release for recovery. Exclude source paths, credentials, restricted materials and raw provider responses from the booth build.

## 4. Interpret the portfolio example

| Assumed state in 2035 | Reference | A. New entries | B. Retention |
| --- | ---: | ---: | ---: |
| US specializations retained from 2023 | 49 | 49 | 51 |
| New US specializations | 6 | 9 | 7 |
| Total US specializations | 55 | 58 | 58 |
| Total Chinese specializations | 69 | 69 | 69 |
| Additional US goods required to reach 70 | 15 | 12 | 12 |

The example applies user assumptions to the 2023 counts. Both plans use a hypothetical five-year budget of USD 1 billion. Changing spending alone leaves the counts unchanged. Equal counts can represent different goods, economic values and supply risks. The growth example uses a hypothetical US starting value of USD 100 billion and a comparator target of USD 150 billion over 12 years. The reported growth rate reaches a tie.

For item-level scenarios, exclude goods held at baseline and reference entries from the set of extra entries. Allow prevented exits only among the reference losses. Check the country, HS revision, basket and horizon. Leave product complexity and supplier effects unavailable when only aggregate counts are provided.

## 5. Prepare a forecast for review

**The JSON is a blocked local preview.** Its `local_record` contains internal notes. Its `body_preview` illustrates a possible request and includes evidence still under review. The dispatch list is empty. Keep this draft local. Before any live run, obtain a shareable reference for the 103 goods, fix the resolution vintage and review date, update the evidence cutoff, reproduce the historical counts and obtain approval for the question, evidence and costs. Generate a fresh request from cleared fields only. Changing a flag on this file cannot provide clearance.

| Arm | Inputs | Required comparison |
| --- | --- | --- |
| P0 | Common question and resolution rule | Omit the `context` field. |
| P1 | P0 plus approved trade or frontier history | Preserve baseline evidence IDs, order and content hashes. |
| P2 | All P1 history plus approved research | Match the P1 baseline exactly and hold the run if no research is cleared. |

Create a distinct provider question for each arm and independent replicate. Context persists on the question. Assign a new replicate number for an independent repetition. On a transport retry, retain the original idempotency key and identical request body. Record both question and task IDs. Compare runs only when the event and resolution rules match. The national 2035 event has no matching local M or H baseline. M covers the defined country–good entry event and H covers a technical frontier jump.

### Checks owned by the application

- Separate policy scenarios from evidence conditions. Verify eligibility, horizon and support for each link between an evidence item and its subject.
- Check for revoked clearance, information created after the cutoff, unresolved definitions, account limits and expected charges.
- Compare the ordered baseline notes in P1 and P2. Validate response completeness and the estimate’s units before human review. Hold partial results.
- Summarize repeated forecasts at the event level. Score a common sample of resolved events using one predeclared outcome vintage. Do not treat missing outcomes as negative observations.

The design PDF describes internal application routes. Consult the [Preseen API reference](https://preseen.com/api/external/docs/) and [workflow guide](https://preseen.com/api/external/docs/guides/) for provider endpoints. Recheck permissions, response schemas and limits before deployment. This appendix contains no credentials, live forecast responses or original research datasets.
