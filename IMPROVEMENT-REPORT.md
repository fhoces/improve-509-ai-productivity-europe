# Improvement report: Artificial Intelligence and Productivity in Europe

| | |
|---|---|
| Study | Artificial Intelligence and Productivity in Europe |
| Authors | Florian Misch, Ben Park, Carlo Pizzinelli and Galen Sher, 2025 |
| Version used | IMF Working Paper WP/25/67 (April 2025), with the CESifo Working Paper 12401 version (2026) |
| Census score before | 3 of 7: method described in detail, no code or data published |
| Census score after | 5 of 7: the chain runs to the main output on public stand-in data and misses it (0.885 against 1.12); marks "our code", "stand-in data (Eurostat 1-digit public tables)", "our choices for unstated parameters" (4 of 7 after the first tier, 10 December) |
| Date | 10 December 2026 (first tier), 11 December 2026 (second tier) |
| Done by | Claude Opus 5.5 (search, plan, code and checks), under the census project's improvement protocol |
| Cost | 16.67 dollars at list prices: 5.54 for the search and plan, 5.93 for the first tier, 5.20 for the second tier |

## 1. Summary
The paper projects that AI raises total factor productivity in Europe by about 1.1 percent over five years in its
preferred scenario (Figure 6). The authors published no code or data, and the weights come from restricted microdata.
This repository adds code for the whole chain. In a first tier the public blocks ran: occupation exposure, and the
adoption regression of Table A2 on Eurostat's tables. In a second tier, at the census project lead's rulings, Eurostat's
public tables at the 1-digit occupation and industry level stood in for the restricted microdata, and the chain ran to
the main output: 0.885 for Europe against the paper's 1.12, 21 percent low. The study moves from 3 to 5 of 7: the chain
runs and does not match.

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

- Second tier, on the stand-in data (all numbers in `improved/out/checks_tier2.txt`):
  - Block check, the Acemoglu baseline at a uniform 23 percent adoption against the paper's Figure 2: the Netherlands
    0.623 to 0.662 against 0.745, the United Kingdom 0.612 to 0.650 against 0.787, Europe 0.585 to 0.623 against
    0.778. Every country comes out low, by a similar share (the two series correlate at 0.91).
  - Main output, Figure 6, preferred scenario: 0.885 against 1.121 (match band 1.075 to 1.15): a miss. Other variants
    of the unstated choices give 0.859 to 0.904.
  - Side checks: Eloundou beta at 23 percent, Europe, 1.266 against 1.483; exposed value added in the preferred
    scenario 6.45 against the paper's 6.8 percent line; adoption after the shift, Bulgaria 7.81 against 8.2 and
    Switzerland 29.07 against 29.3.

## 5. What it does not do
It does not reproduce the 1.1 percent. The likely causes, not proven: the labour share (compensation over value added
by section from Eurostat gives about 0.51, while the paper's numbers imply about 0.61; the paper does not define it),
which lowers every scenario by about a fifth; and the adoption block, which adds about 8 percent at the European level.
The points settled at the census project lead's rulings, each recorded as a mark and none tuned: the adoption
regression has 320 observations against the paper's 265; the United Kingdom's national accounts come from the OECD,
since Eurostat no longer carries them; the 17 country-sections with no 2016 wage are left out; Europe is the simple
mean of the countries.

## 6. Choices the paper does not state
All in `improved/out/choices.tsv`. The main ones: the Labour Cost Survey item for wages (D111, chosen because it gives
the paper's 19.2); simple means across crosswalk links; the observation gate on the adoption sample.

## 7. How to get the data
See the README: the public tables by script, the microdata by application to Eurostat.

## 8. How to run it
Python 3; the commands are in `improved/README.md`. The census project ran the second tier's commands again from a
separate copy: the nine output files they write, the main output among them, came out byte-identical.

## 9. Files
`original/README.md`: what the authors published. `improved/code/`: the scripts. `improved/out/`: our outputs, checks
and choices. `improved/test/`: the test on made-up files. `improved/inputs/SOURCES.tsv`: every input with its source
and hash.
