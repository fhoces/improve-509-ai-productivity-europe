"""Cumulative medium-term TFP gain from AI by country and for Europe (paper, Section 3 and Appendix 1; method of
Acemoglu 2024).

gain_c (percent) = 100 x sum over sections j of  s_cj x LS x e_cj x a_cj x 0.27
  s_cj  value-added share of section j among the country's kept sections (B to S, A, T and U out)
  LS    labour share: by section, D1 / B1G of section j (default), or the country average, the value-added-weighted
        mean of the sectoral shares (paper, Appendix 1) (--labour-share country)
  e_cj  industry exposure (03_weights.py), for one measure
  a_cj  adoption rate as a fraction: uniform (e.g. 23 or 18 percent) or a country-section file (02_adoption.py)
  0.27  labour cost saving (Acemoglu 2024)
Also written: exposed value added, 100 x sum s_cj x e_cj x a_cj (the paper's "AI exposed value added", 6.8 percent
in the preferred scenario, is reported against it, not used as a gate).
Europe: --europe simple (mean of countries, default), va (weights: value added of the kept sections), gdp (GDP).

Run: python3 code/04_gain.py --exposure out/industry_exposure.csv --measure elo_beta
        --adoption uniform:23 | --adoption out/adoption_cs.csv --adoption-col shifted
        [--na national_accounts.csv] [--labour-share section|country] [--europe simple|va|gdp] [--saving 0.27]
        [--name scenario]
Out: out/gains_<name>.csv (geo, gain, exposed_va; last row Europe)
"""
import argparse, io, os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EU, OUT, NA_YEAR, SAMPLE, national_accounts, eur_rate


def read(path, **kw):
    with open(path) as f:
        txt = f.read()
    if txt.startswith("MADE UP"):
        txt = txt.split("\n", 1)[1]
    return pd.read_csv(io.StringIO(txt), **kw)


def gdp_weights(geos):
    g = pd.read_csv(os.path.join(EU, "gdp.csv"))
    w = {r.geo: r.value for r in g.itertuples() if r.geo in geos and r.time == NA_YEAR.get(r.geo, 2023)}
    if "UK" in geos and "UK" not in w:  # UK: total gross value added, OECD, 2019, GBP at the 2019 average rate
        uk = pd.read_csv(os.path.join(EU, "oecd_uk_va_2019.csv"))
        uk = uk[(uk.SECTOR == "S1") & (uk.PRICE_BASE == "V") & (uk.TRANSACTION == "B1G") & (uk.ACTIVITY == "_T")]
        w["UK"] = float(uk.OBS_VALUE.iloc[0]) / eur_rate("GBP", 2019)
    return w


def compute(na, expo, adopt, labour_share="section", saving=0.27):
    """na: geo, nace_r2, B1G, ls; expo: geo, nace_r2, exposure; adopt: geo, nace_r2, a (fraction)."""
    d = na.merge(expo, on=["geo", "nace_r2"]).merge(adopt, on=["geo", "nace_r2"])
    d = d.dropna(subset=["B1G", "ls", "exposure", "a"])
    rows = []
    for g, x in d.groupby("geo"):
        s = x.B1G / x.B1G.sum()
        ls = x.ls if labour_share == "section" else float((s * x.ls).sum())
        rows.append({"geo": g, "gain": 100 * float((s * ls * x.exposure * x.a * saving).sum()),
                     "exposed_va": 100 * float((s * x.exposure * x.a).sum()), "va_kept": float(x.B1G.sum()),
                     "sections": len(x)})
    return pd.DataFrame(rows)


def europe(res, how, weights=None):
    if how == "simple":
        w = np.ones(len(res))
    elif how == "va":
        w = res.va_kept.values
    else:
        w = np.array([weights[g] for g in res.geo])
    return {"geo": "Europe", "gain": float(np.average(res.gain, weights=w)),
            "exposed_va": float(np.average(res.exposed_va, weights=w)), "va_kept": float(res.va_kept.sum()),
            "sections": np.nan}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exposure", required=True)
    ap.add_argument("--measure", required=True)
    ap.add_argument("--adoption", required=True)
    ap.add_argument("--adoption-col", default="shifted")
    ap.add_argument("--na", default=None)
    ap.add_argument("--labour-share", default="section", choices=["section", "country"])
    ap.add_argument("--europe", default="simple", choices=["simple", "va", "gdp"])
    ap.add_argument("--saving", type=float, default=0.27)
    ap.add_argument("--name", default=None)
    ap.add_argument("--outdir", default=OUT)
    a = ap.parse_args()

    na = read(a.na) if a.na else national_accounts()
    expo = read(a.exposure)
    expo = expo[expo.measure == a.measure][["geo", "nace_r2", "exposure"]]
    if a.adoption.startswith("uniform:"):
        rate = float(a.adoption.split(":")[1]) / 100
        adopt = na[["geo", "nace_r2"]].assign(a=rate)
    else:
        ad = read(a.adoption)
        adopt = ad[["geo", "nace_r2"]].assign(a=ad[a.adoption_col] / 100)
    res = compute(na, expo, adopt, a.labour_share, a.saving)
    w = gdp_weights(set(res.geo)) if a.europe == "gdp" else None
    res = pd.concat([res, pd.DataFrame([europe(res, a.europe, w)])], ignore_index=True)
    name = a.name or f"{a.measure}_{a.adoption.replace(':', '').replace('/', '_')}"
    os.makedirs(a.outdir, exist_ok=True)
    p = os.path.join(a.outdir, f"gains_{name}.csv")
    res.to_csv(p, index=False)
    print(f"wrote {p}")


if __name__ == "__main__":
    main()
