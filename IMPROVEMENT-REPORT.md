# Improvement report: Artificial Intelligence and Productivity in Europe

| | |
|---|---|
| Study | Artificial Intelligence and Productivity in Europe |
| Authors | Florian Misch, Ben Park, Carlo Pizzinelli and Galen Sher, 2025 |
| Version used | IMF Working Paper WP/25/67 (April 2025), with the CESifo Working Paper 12401 version (2026) |
| Census score before | 3 of 7: method described in detail, no code or data published |
| Census score after | 4 of 7: code written by the census project, not run to the main output; mark "our code" |
| Date | 10 December 2026 |
| Done by | Claude Opus 5.5 (search, plan, code and checks), under the census project's improvement protocol |
| Cost | 11.47 dollars at list prices: 5.54 for the search and plan, 5.93 for the code and checks |

## 1. Summary
The paper projects that AI raises total factor productivity in Europe by about 1.1 percent over five years in its
preferred scenario (Figure 6). The authors published no code or data, and the weights come from restricted microdata.
This repository adds code for the whole chain. The public blocks run: occupation exposure, and the adoption regression
of Table A2 on Eurostat's tables. The chain stops before the main output, at a gate on the adoption sample. The study
moves from 3 to 4 of 7.

## 2. What the authors published
The paper only. See `original/README.md`.

## 3. What was improved
Four scripts: occupation exposure from the public exposure files and crosswalks; the adoption regression of Table A2
with its prediction; industry exposure from wage-bill weights; the gain by country and the European average. A fetch
script downloads every public table and records its hash.

## 4. How it was checked
- Inputs: the EU27 hourly wage of 2016 comes out at 19.33 against the paper's "around 19.2"; Acemoglu's exposure share
  at 19.98 percent against the 19.9 the paper cites.
- Exposure: 128 of the 130 ISCO-08 three-digit groups get a value (the two without are armed forces officers).
- Adoption, Table A2 column 2: slope 0.496 (standard error 0.110) against the paper's 0.52 (0.10), inside the plan's
  band; column 1: 0.697 (0.180) against 0.75 (0.22). But the regression has 320 observations from 32 countries against
  the paper's 265 from 30, outside the plan's gate of 265 plus or minus 15, so the script stops before predicting
  adoption. The likely cause is a later release of Eurostat's 2023 AI-use table with more published cells; this is not
  proven.
- The wage-bill and gain blocks pass a test on made-up files with answers known in closed form: 8 of 8 checks. The
  census project ran the test and the adoption block again from a separate copy, with the same results.

## 5. What it does not do
It does not produce the 1.1 percent. Three points wait on rulings by the census project's lead before a second tier
with public stand-ins for the microdata: whether to go past the adoption gate; the use of OECD figures for the United
Kingdom, which Eurostat no longer carries; and what to do for countries with no 2016 wage in some sections.

## 6. Choices the paper does not state
All in `improved/out/choices.tsv`. The main ones: the Labour Cost Survey item for wages (D111, chosen because it gives
the paper's 19.2); simple means across crosswalk links; the observation gate on the adoption sample.

## 7. How to get the data
See the README: the public tables by script, the microdata by application to Eurostat.

## 8. How to run it
Python 3; the commands are in `improved/README.md`.

## 9. Files
`original/README.md`: what the authors published. `improved/code/`: the scripts. `improved/out/`: our outputs, checks
and choices. `improved/test/`: the test on made-up files. `improved/inputs/SOURCES.tsv`: every input with its source
and hash.
