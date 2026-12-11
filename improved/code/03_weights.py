"""Industry exposure by country and NACE section: occupation exposure weighted by the occupation's wage bill within
the industry (paper, Appendix 1, "Wage bill at the occupation-industry level").

Inputs (CSV, header line first; a line starting with "MADE UP" before the header is skipped):
  hours:    geo, nace_r2, isco, hours      hours worked by country, section and occupation (ISCO-08 code at any
                                           digit level, as a string of digits, e.g. "251", "25" or "2")
  wages:    geo, isco, wage                hourly wage by country and occupation (any digit level)
  exposure: measure, digits, isco, value   output of 01_exposure.py
Rules:
  wage bill = hours x wage. An hours code takes the wage of its longest prefix present for that country (the paper
  merges 3-digit EU-LFS occupations with their 2-digit EU-SILC wage; same wage in all industries).
  An hours code takes the exposure of the same code (3-digit hours, 3-digit exposure; 1-digit hours, 1-digit).
  Industry exposure = sum(wage bill x exposure) / sum(wage bill), over occupations with a wage and an exposure.
  Rows with no wage or no exposure are dropped and counted.

Run: python3 code/03_weights.py --hours H.csv --wages W.csv [--exposure out/exposure_isco_flat.csv] [--out F.csv]
Out: industry exposure, columns geo, nace_r2, measure, exposure, wage_bill, dropped_hours_share
"""
import argparse, io, os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(path, **kw):
    with open(path) as f:
        txt = f.read()
    if txt.startswith("MADE UP"):
        txt = txt.split("\n", 1)[1]
    return pd.read_csv(io.StringIO(txt), **kw)


def industry_exposure(hours, wages, expo):
    hours = hours.copy()
    wmap = {(g, c): w for g, c, w in wages[["geo", "isco", "wage"]].itertuples(index=False)}

    def wage_for(g, c):
        for k in range(len(c), 0, -1):
            if (g, c[:k]) in wmap:
                return wmap[(g, c[:k])]
        return float("nan")

    hours["wage"] = [wage_for(g, c) for g, c in zip(hours.geo, hours.isco)]
    hours["wb"] = hours.hours * hours.wage
    out = []
    for m, e in expo.groupby("measure"):
        emap = dict(zip(e.isco, e.value))
        h = hours.copy()
        h["x"] = h.isco.map(emap)
        ok = h.dropna(subset=["wb", "x"])
        tot = h.groupby(["geo", "nace_r2"]).hours.sum()
        g = ok.groupby(["geo", "nace_r2"]).apply(
            lambda d: pd.Series({"exposure": (d.wb * d.x).sum() / d.wb.sum(), "wage_bill": d.wb.sum(),
                                 "kept_hours": d.hours.sum()}), include_groups=False).reset_index()
        g["dropped_hours_share"] = 1 - g.kept_hours / g.set_index(["geo", "nace_r2"]).index.map(tot)
        g.insert(2, "measure", m)
        out.append(g.drop(columns="kept_hours"))
    return pd.concat(out, ignore_index=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", required=True)
    ap.add_argument("--wages", required=True)
    ap.add_argument("--exposure", default=os.path.join(ROOT, "out", "exposure_isco_flat.csv"))
    ap.add_argument("--out", default=os.path.join(ROOT, "out", "industry_exposure.csv"))
    a = ap.parse_args()
    hours = read(a.hours, dtype={"isco": str})
    wages = read(a.wages, dtype={"isco": str})
    expo = read(a.exposure, dtype={"isco": str})
    res = industry_exposure(hours, wages, expo)
    res.to_csv(a.out, index=False)
    print(f"wrote {a.out}: {len(res)} rows")


if __name__ == "__main__":
    main()
