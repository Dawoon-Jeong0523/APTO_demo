# APTO Technology Investment Studio

[Open the public workshop](https://apto-investment-studio.wholedelta17.chatgpt.site) · [Print the booth QR sign](APTO_Studio_Booth_QR.pdf)

**Where would you invest $1 billion over five years?** The visitor weighs entering new export markets against retaining existing U.S. specializations in AI-enabling goods. The session ends with a technical milestone and a printable decision brief.

## Run the 90-second demonstration

1. In **Trade landscape**, compare 2007 with 2023. In 2023 the U.S. had 53 specializations and China had 66. Holding China fixed, gaining 13 would tie and 14 would put the U.S. ahead.
2. Return to 2023 and select **Explore investment options**. Choose Plan B, then **Test plan B**. Both plans start at 58 goods in 2035 under different assumptions. The reference path has 55. China has 69.
3. In **Investment plans**, reduce U.S. losses from four to zero. Plan B can no longer prevent two losses. Plan A now has 62 goods and B has 60. Discuss what evidence would justify either assumption. Adjust funding separately to check feasibility against the cap.
4. Choose **Technology test**. Compare the requirements for an 800 Gbps link over 2 km and 10 km, or try a performance jump. Open **Evidence review** and discuss how a forecaster might assess the same question with different evidence.
5. Add a short decision note, open **Decision brief**, then print or save it. Use **Reset** before the next visitor. Notes are held in page memory and cleared on reset or reload. A printed or downloaded copy stays with its recipient.

## Evidence and scope

The workshop uses two country-level snapshots reported in the December 1, 2026 APTO research presentation, slides 3 and 5–6. A specialization means export RCA strictly above 1 for a good in a fixed basket of 103 HS 2007 goods. The count measures export breadth. It does not measure total exports, domestic output or general AI capability. Product-level replication remains a Midway task.

All future entries, losses, dollar targets, technical tests and budgets are illustrative. The calculator keeps funding allocations separate from assumed effects. No estimated policy multiplier or measured probability is available. The Preseen section previews evidence conditions locally. It submits nothing and has no credentials. Research-specific code and data checks are documented in the private kit.

## Use or rebuild offline

Open the repository's `index.html` directly in a modern browser. No server, account or network is needed. For the booth, copy only that file or distribute the ZIP made below. Use Python 3.11+ and Node.js 18+ for development. No package installation is required.

```bash
python3 -B websrc/build.py --zip APTO_Studio_Offline_Demo.zip
node websrc/model.test.cjs
(
  cd websrc
  python3 -B -m unittest -v test_forecast
  python3 -B forecast.py preview --event national-2035 --arm P1
  python3 -B forecast.py import-response --fixture partial --dry-run
)
```

Edit `websrc/frame.html`, `studio.css`, `model.js` and `studio.js` under `websrc/`, then rebuild. The preview should report `blocked`. An incomplete fixture should be held with a null probability. The public site serves the reviewed standalone page on a separate host. Pushing to this private repository does not update that site automatically. Republish only the checked HTML after changes. Keep the private kit, raw data, credentials, logs and request drafts off all public hosts.

## Continue on Midway

The published workshop is the starting implementation. The English design sets out the subsequent research workflow and verification gates. Place this checkout under `/project/jevans/Dawoon/APTO_tool` or merge the kit into the existing project without overwriting local work.

- [Start here](docs/APTO_Midway_Build_EN/START_HERE.md)
- [English implementation design (PDF)](docs/APTO_Midway_Build_EN/APTO_Studio_Implementation_Design_EN.pdf) and [editable Word copy](docs/APTO_Midway_Build_EN/APTO_Studio_Implementation_Design_EN.docx)
- [English coding prompt](docs/APTO_Midway_Build_EN/APTO_Midway_Build_Prompt_EN.md)
- [Technical appendix, source inventory and checks](docs/APTO_Midway_Build_EN/technical_appendix/README_EN.md)

```bash
cd /project/jevans/Dawoon/APTO_tool/docs/APTO_Midway_Build_EN
sha256sum -c SHA256SUMS
cd technical_appendix
python3 -B validate_sources.py
python3 -B check_cases.py
python3 -B test_contracts.py -v
```

Use the build prompt in a Midway coding session with permission to read the project directories. The package tests check consistency and arithmetic. They do not establish that a given Midway path exists or that the original results replicate. The source inventory is a set of candidates for review.
