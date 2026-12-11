# Artificial Intelligence and Productivity in Europe: code written from the paper

Misch, Park, Pizzinelli and Sher, "Artificial Intelligence and Productivity in Europe", IMF Working Paper WP/25/67
(April 2025), also CESifo Working Paper 12401 (2026). The authors published no code and no data. This folder holds
code written from the paper's description of the chain behind its main output: the Europe-wide average cumulative
five-year TFP gain from AI in the preferred scenario (Figure 6, about 1.1 percent).

Built on 2026-12-10 by an agent (Opus 5.5) following the improvement plan of the census project. State: the code is
complete and passes an execution test on made-up files; the adoption block, run on Eurostat's public tables, stopped
at its gate (see "Status"). The chain has not been run to the main output.

## Status

- Exposure block (01): runs on the published exposure files and crosswalks. 430 ISCO-08 4-digit codes and 128 of 130
  3-digit groups receive a value (no value for 011 and 021, armed forces officers) (`out/exposure_hops.txt`).
- Adoption block (02): runs on Eurostat. Table A2 column (2): slope 0.496 (se 0.110) against the paper's 0.52 (0.10);
  column (1): 0.697 (0.180) against 0.75 (0.22). The number of observations is 320 (32 countries) against the paper's
  265 (30 countries), outside the plan's gate of 265 plus or minus 15: the script stops before predicting
  (`out/adoption_regression.txt`, alternatives in `out/adoption_panels.txt`). The likely cause is a later release of
  the 2023 AI-use table with more published cells; not proven.
- Wage-bill and gain blocks (03, 04): pass the made-up test (`test/RESULT.txt`). The restricted EU-LFS and EU-SILC
  inputs are not here.
- UK national accounts: Eurostat no longer carries the UK in nama_10_a64; the code takes the OECD's figures for 2019
  instead (a proposal awaiting a ruling).

## Scripts (run from this folder, Python 3 with pandas, numpy, statsmodels)

| Script | What it does | Output |
|---|---|---|
| `code/fetch_eurostat.py [tier1\|tier2\|oecd\|all]` | Downloads the public tables by script (Eurostat API, OECD SDMX), saves raw JSON and a tidy CSV, records address, date and sha256 in `inputs/SOURCES.tsv` | `inputs/eurostat/` |
| `code/01_exposure.py [--groups flat\|nested]` | Occupation exposure (Eloundou et al. alpha, beta, gamma; Acemoglu 2024) from O*NET-SOC 2019 / SOC 2018 to SOC 2010 to ISCO-08 4-digit by simple means, then 3-, 2- and 1-digit groups | `out/exposure_isco_<groups>.csv`, `out/exposure_hops.txt` |
| `code/02_adoption.py [--wage-year 2016\|2020] [--cluster twoway\|country\|sector] [--panel all\|sample] [--past-gate]` | Table A2 columns (1) to (4) on Eurostat data, gate S3, then (only if the gate passes, or with `--past-gate` into `out/diagnostics-past-gate/`) the 2023 prediction by country and section, the value-added-weighted mean, the shifted and rescaled series | `out/adoption_regression.txt`, `out/adoption_panel.csv`, `adoption_cs.csv`, `adoption_country.csv` |
| `code/diag_adoption_panels.py` | Columns (1) and (2) on alternative panels, for the gate report | `out/adoption_panels.txt` |
| `code/03_weights.py --hours H --wages W [--exposure E] [--out F]` | Industry exposure: occupation exposure weighted by wage bill (hours x wage) within country and section | industry exposure CSV |
| `code/04_gain.py --exposure F --measure M --adoption uniform:23\|<file> [--adoption-col shifted] [--labour-share section\|country] [--europe simple\|va\|gdp] [--na N] [--saving 0.27]` | Gain by country and the Europe average | `out/gains_<name>.csv` |
| `code/common.py` | Sample countries, sections, national accounts loader (value added and compensation by section) | |
| `test/run_test.py` | Execution test of 03 and 04 on made-up files (`test/madeup/`); results only as passed or failed | `test/RESULT.txt` |

## Input layout for the restricted block (03_weights.py)

- hours: `geo, nace_r2, isco, hours`: hours worked by country (Eurostat code), NACE Rev.2 section letter and ISCO-08
  occupation (string of digits, any level, e.g. `251`, `25`, `2`). The paper: EU-LFS 2023 (UK 2019), ISCO 3-digit
  (1-digit for Malta, Luxembourg, the Netherlands and the UK), sections B to S.
- wages: `geo, isco, wage`: hourly wage by country and occupation. The paper: EU-SILC, yearly labour income divided
  by weekly hours times 52, ISCO 2-digit (1-digit for a few countries); Structure of Earnings Survey tabulations for
  the Netherlands and the UK.
- An hours code takes the wage of its longest prefix (3-digit hours, 2-digit wage) and the exposure of the same code.

## How to get each input

- Eurostat public tables (by script, `code/fetch_eurostat.py`): isoc_eb_ain2 (AI use, 2023), lc_ncost_r2 (Labour
  Cost Survey 2016 and 2020), nama_10_a64 (value added and compensation by section), nama_10_gdp, ert_bil_eur_a
  (exchange rates); for the stand-in tier: lfsa_eisn2 (employed persons by ISCO and NACE), lfsa_ewhuis (usual weekly
  hours by ISCO), earn_ses18_47 (Structure of Earnings Survey 2018, hourly earnings by ISCO and NACE).
- OECD Table 6 (value added and its components by activity), UK 2019, by script.
- EU-LFS and EU-SILC microdata: restricted. Eurostat grants access to research entities on a research proposal
  (the route the authors took; their footnote 5 says access for the Netherlands was not granted).
- Copies under `inputs/disk/` (hashes in `inputs/SOURCES.tsv`): Eloundou et al. `occ_level.csv` (their public GitHub
  repository GPTs-are-GPTs); the BLS SOC 2010 to 2018 crosswalk (bls.gov); an ISCO-08 to SOC 2010 crosswalk in the
  layout of the BLS file, taken from another public package (AIlabour), origin not proven; Acemoglu (2024)
  `occ_exposure.csv`, `merged_wages.csv`, `labor_shares.csv` (the author's public replication package).

## Choices

Every choice the paper does not settle is in `out/choices.tsv` (choice, options, chosen, why, paper line).

## How to run the chain (once the gate is cleared)

```
python3 code/fetch_eurostat.py all
python3 code/01_exposure.py
python3 code/02_adoption.py
python3 code/03_weights.py --hours <hours.csv> --wages <wages.csv>
python3 code/04_gain.py --exposure out/industry_exposure.csv --measure elo_beta --adoption out/adoption_cs.csv --adoption-col shifted --name preferred
python3 test/run_test.py
```

## Tier 2 (2026-12-11): Eurostat 1-digit stand-in

Ruling R1 of the project lead (2026-12-11, "Yes, stand-in"): Eurostat's public 1-digit tables count as a stand-in for
the restricted EU-LFS and EU-SILC microdata. Match rule for the main output (R2): 1.075 to 1.15 against Figure 6's
1.12. Built by an agent (Opus 5.5) in this folder, which is the current copy (the folder improve-work/509 of the
census project is the tier 1 copy; `inputs/` was copied from there on 2026-12-11, every sha256 equal to SOURCES.tsv).

State: stopped at the plan's stop S4. The stand-in block misses the Netherlands and the UK by 11 to 22 percent, and
every country is low by about the same factor. The diagnostics point at the labour share term, not the stand-in data
(`out/checks_tier2.txt`). The main output was not computed: S4 is open, and so are S3 (adoption N) and the UK national
accounts source from tier 1.

| Script | What it does | Output |
|---|---|---|
| `code/05_figure_targets.py [pdf]` | Reads the authors' values off the vector Figures 2, 3, 4 and 6 (PDF pages 11 to 15) | `out/figure_targets.csv` |
| `code/06_europe_average.py` | Which average of the authors' own country points gives their "Europe" point (simple, GDP, value added) | `out/europe_average.txt` |
| `code/07_standin.py [--ses-nace B-S_X_O\|B-S]` | Hours (persons x usual hours by ISCO major group and section) and wages (SES 2018 by ISCO major group) in the layout of `03_weights.py` | `inputs/standin_hours.csv`, `inputs/standin_wages.csv`, `out/standin_report.txt` |

Run of the block check (Acemoglu baseline at uniform 23 percent; Eloundou beta at 23 percent as a second check):

```
python3 code/05_figure_targets.py
python3 code/06_europe_average.py
python3 code/07_standin.py
for g in flat nested; do
  python3 code/03_weights.py --hours inputs/standin_hours.csv --wages inputs/standin_wages.csv \
      --exposure out/exposure_isco_$g.csv --out out/tier2/industry_exposure_$g.csv
  for ls in section country; do
    python3 code/04_gain.py --exposure out/tier2/industry_exposure_$g.csv --measure ace --adoption uniform:23 \
        --labour-share $ls --name baseline_${g}_$ls --outdir out/tier2
  done
  python3 code/04_gain.py --exposure out/tier2/industry_exposure_$g.csv --measure elo_beta --adoption uniform:23 \
      --name elobeta23_${g}_section --outdir out/tier2
done
```

Tier 1 files changed in tier 2, by appending only: this README (this section) and `out/choices.tsv` (7 rows at the
end, from "Hours by occupation and section"). `code/fetch_eurostat.py` was edited and then restored; it is
byte-identical to the tier 1 copy. No other tier 1 file changed.

### Tier 2, continued (2026-12-11): run through to the main output

The project lead's answer on S4: "Run through, record the miss". The open points were taken as marks, not fixed: S3
waived (adoption N 320 against 265), the UK national accounts from the OECD, the 17 country-sections with no 2016 wage
left out, the simple mean for Europe, the labour share as built. Nothing was tuned.

Result: the preferred scenario gives 0.885 for Europe against 1.121 (band 1.075 to 1.15): a miss, 21 percent low.
Variants 0.838 to 0.904. Side checks and the reading of the gap in `out/checks_tier2.txt`. Level 5 of 7.

```
python3 code/02_adoption.py --past-gate      # writes out/diagnostics-past-gate/adoption_cs.csv
python3 code/04_gain.py --exposure out/tier2/industry_exposure_nested.csv --measure elo_beta \
    --adoption out/diagnostics-past-gate/adoption_cs.csv --adoption-col shifted --name preferred_nested_section \
    --outdir out/tier2
```

Five rows added at the end of `out/choices.tsv` (from "Adoption gate S3").

