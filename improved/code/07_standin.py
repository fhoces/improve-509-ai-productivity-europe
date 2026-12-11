"""Stand-in hours and wages from Eurostat's public 1-digit tables (tier 2, plan action 13; ruling R1 of 2026-12-11:
"Yes, stand-in").

The paper uses EU-LFS microdata (hours by country, NACE section and ISCO 3-digit, 2023) and EU-SILC microdata
(hourly wage by country and ISCO 2-digit), both restricted. For the Netherlands and the UK the authors used Eurostat's
public 1-digit tables instead (Appendix 1). This script builds those public inputs for all 31 countries, in the
layout of 03_weights.py:

  hours (geo, nace_r2, isco, hours): employed persons by ISCO-08 major group and NACE section (lfsa_eisn2, thousands,
        2023, UK 2019) x usual weekly hours of the employed by ISCO major group (lfsa_ewhuis, all sections, same year).
        No public table gives hours by occupation and section: hours per worker are the same in every section.
  wages (geo, isco, wage): mean hourly earnings by ISCO major group, Structure of Earnings Survey 2018 (earn_ses18_47,
        enterprises with 10+ employees, euro), over sections B to S excluding O (--ses-nace B-S_X_O, default: the one
        aggregate published for all 31 countries; Austria, Belgium, Greece and Portugal publish no B-S total) or
        B to S (--ses-nace B-S, with B-S_X_O for those four). Same wage in every section, as in the paper.
Gaps (each counted in out/standin_report.txt):
  - a (section, occupation) cell not published (confidential or too small): no hours (left out).
  - an occupation with no usual-hours value: the country's all-occupation usual hours.
  - an occupation with no SES wage (ISCO 0, armed forces, is not in the SES; a few other cells): the country's
    all-occupation SES wage.

Run: python3 code/07_standin.py [--ses-nace B-S_X_O|B-S]
Out: inputs/standin_hours.csv, inputs/standin_wages.csv (built, not fetched), out/standin_report.txt
"""
import argparse, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, EU, OUT, SAMPLE, SECTIONS, NA_YEAR

OCC = [f"OC{i}" for i in range(10)]


def build(ses_nace="B-S_X_O"):
    rep = []
    p = pd.read_csv(os.path.join(EU, "lfs_persons_isco_nace.csv"))
    p = p[p.geo.isin(SAMPLE)]
    p = p[p.apply(lambda r: r.time == NA_YEAR[r.geo], axis=1)]
    cells = p[p.nace_r2.isin(SECTIONS) & p.isco08.isin(OCC)]
    sect_tot = p[p.nace_r2.isin(SECTIONS) & (p.isco08 == "TOTAL")].groupby("geo").value.sum()
    h = pd.read_csv(os.path.join(EU, "lfs_hours_isco.csv"))
    h = h[h.geo.isin(SAMPLE)]
    h = h[h.apply(lambda r: r.time == NA_YEAR[r.geo], axis=1)]
    hmap = {(r.geo, r.isco08): r.value for r in h.itertuples()}
    s = pd.read_csv(os.path.join(EU, "ses_hourly_isco.csv"))
    s = s[s.geo.isin(SAMPLE)]
    wmap = {}
    for r in s.itertuples():
        if r.nace_r2 == ses_nace:
            wmap[(r.geo, r.isco08)] = r.value
    if ses_nace == "B-S":  # four countries publish only the total without O
        for r in s.itertuples():
            if r.nace_r2 == "B-S_X_O" and r.geo in ("AT", "BE", "EL", "PT"):
                wmap[(r.geo, r.isco08)] = r.value

    hours_rows, wage_rows = [], []
    rep.append("geo, persons cells published (of 180), share of section persons covered, occupations with fallback "
               "hours, occupations with fallback wage")
    for g in SAMPLE:
        c = cells[cells.geo == g]
        fb_h, fb_w = [], []
        for o in OCC:
            hv = hmap.get((g, o))
            if pd.isna(hv) if hv is not None else True:
                hv = hmap[(g, "TOTAL")]
                fb_h.append(o)
            for r in c[c.isco08 == o].itertuples():
                hours_rows.append((g, r.nace_r2, o[2:], r.value * 1000 * hv))
            wv = wmap.get((g, o))
            if wv is None or pd.isna(wv):
                wv = wmap[(g, "TOTAL")]
                fb_w.append(o)
            wage_rows.append((g, o[2:], wv))
        cov = c.value.sum() / sect_tot[g]
        rep.append(f"{g}, {len(c)}, {cov:.3f}, {' '.join(fb_h) or '-'}, {' '.join(fb_w) or '-'}")
    hours = pd.DataFrame(hours_rows, columns=["geo", "nace_r2", "isco", "hours"])
    wages = pd.DataFrame(wage_rows, columns=["geo", "isco", "wage"])
    return hours, wages, rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ses-nace", default="B-S_X_O", choices=["B-S_X_O", "B-S"])
    a = ap.parse_args()
    hours, wages, rep = build(a.ses_nace)
    suf = "" if a.ses_nace == "B-S_X_O" else "_bs"
    hours.to_csv(os.path.join(ROOT, "inputs", "standin_hours.csv"), index=False)
    wages.to_csv(os.path.join(ROOT, "inputs", f"standin_wages{suf}.csv"), index=False)
    open(os.path.join(OUT, f"standin_report{suf}.txt"), "w").write("\n".join(rep) + "\n")
    print("\n".join(rep))
    print(f"hours rows {len(hours)}, wage rows {len(wages)}")


if __name__ == "__main__":
    main()
