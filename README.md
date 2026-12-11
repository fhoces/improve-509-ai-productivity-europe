# Improvement of "Artificial Intelligence and Productivity in Europe" (Misch, Park, Pizzinelli and Sher)

IMF Working Paper WP/25/67, April 2025.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds the code of one improvement made by the census of quantitative analyses of AI and the US economy.
It was carried out on 10 December 2026. It holds code and our outputs, and no input data.

## What is original and what is improved

| Folder | What it holds | Who wrote it |
|---|---|---|
| `original/` | A README: the authors published no code or data | (nothing of the authors' to copy) |
| `improved/` | Python code for the chain to the Europe-wide five-year TFP gain of Figure 6: occupation exposure, the adoption regression of Table A2 on Eurostat data, the wage-bill weights, and the gain by country; our outputs; the list of choices; a test on made-up files | the census project |

## How to get the data

- Public, by script (`improved/code/fetch_eurostat.py`): the Eurostat tables and the OECD table named in
  `improved/README.md`. Addresses, dates and hashes are in `improved/inputs/SOURCES.tsv`.
- Public files of other authors: Eloundou and others (`occ_level.csv`, their GitHub repository), the BLS SOC 2010 to 2018
  crosswalk, an ISCO-08 to SOC 2010 crosswalk, Acemoglu (2024).
- Restricted: EU-LFS and EU-SILC microdata, granted by Eurostat to research entities on a research proposal. Nothing
  restricted was obtained in this improvement. The layout the code expects is in `improved/README.md`.

## Running

Python 3 with pandas, numpy and statsmodels. The commands are in `improved/README.md`; `python3 test/run_test.py` runs
the test on made-up files. The census project ran the test and the adoption block again from a separate copy, with the
same results.
