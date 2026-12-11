"""AI adoption rates by country and section (paper, Appendix 3 and Table A2).

1. Panel: share of enterprises (10+ employees) using at least one AI technology in 2023 (Eurostat isoc_eb_ain2,
   E_AI_TANY, PC_ENT) on the hourly wage of 2016 (Labour Cost Survey, lc_ncost_r2, D111 wages and salaries,
   euro per hour, 10+ employees), by country and the 11 single NACE sections of the AI table.
   Every country with both values enters (inner join).
2. Table A2 columns (1) wage 2016 with country and sector fixed effects, (2) wage 2016 alone, (3) wage of 2020 with
   both fixed effects (the paper uses 2021; the Labour Cost Survey has 2016 and 2020 only), (4) labour cost (D01) with
   both fixed effects. Standard errors clustered by country and sector (two-way, default) or one-way (switch).
3. Prediction from column (2) for every sample country and section B to S (A, T, U out), sector O included,
   from the wage of --wage-year (2016 default). Mean weighted by value added over sections B to S excluding O and
   over countries; shifted = prediction - mean + 18; rescaled = prediction * 18 / mean.

Run: python3 code/02_adoption.py [--wage-year 2016|2020] [--cluster twoway|country|sector] [--past-gate]
     [--panel all|sample]  (sample = only the paper's 31 countries enter the regression)
Out: out/adoption_regression.txt, out/adoption_cs.csv, out/adoption_country.csv
"""
import argparse, os, sys
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EU, OUT, SAMPLE, SECTIONS, AI_SECTIONS, national_accounts

TARGET = 18.0


def load_panel(lcstruct="D111", year=2016):
    ai = pd.read_csv(os.path.join(EU, "ai_use_2023.csv"))
    ai = ai[ai.nace_r2.isin(AI_SECTIONS) & ~ai.geo.isin(["EU27_2020", "EA"])]
    ai = ai[["geo", "nace_r2", "value"]].rename(columns={"value": "ai"})
    w = wages(lcstruct, year)
    return ai.merge(w, on=["geo", "nace_r2"], how="inner").dropna()


def wages(lcstruct="D111", year=2016):
    lc = pd.read_csv(os.path.join(EU, "lcs_hourly.csv"))
    lc = lc[(lc.lcstruct == lcstruct) & (lc.time == year)]
    return lc[["geo", "nace_r2", "value"]].rename(columns={"value": "wage"})


def fit(df, formula, cluster):
    d = df.reset_index(drop=True)
    if cluster == "twoway":
        g = np.column_stack([pd.factorize(d.geo)[0], pd.factorize(d.nace_r2)[0]])
    else:
        g = pd.factorize(d.geo if cluster == "country" else d.nace_r2)[0]
    return smf.ols(formula, data=d).fit(cov_type="cluster", cov_kwds={"groups": g})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wage-year", type=int, default=2016)
    ap.add_argument("--cluster", default="twoway", choices=["twoway", "country", "sector"])
    ap.add_argument("--panel", default="all", choices=["all", "sample"])
    ap.add_argument("--tag", default="")
    ap.add_argument("--past-gate", action="store_true",
                    help="predict even when gate S3 fails (off by default; output goes to out/diagnostics-past-gate/)")
    a = ap.parse_args()

    lines = []
    p16 = load_panel("D111", 2016)
    if a.panel == "sample":
        p16 = p16[p16.geo.isin(SAMPLE)]
    p20 = load_panel("D111", 2020)
    pl = load_panel("D01", 2016)
    if a.panel == "sample":
        p20, pl = p20[p20.geo.isin(SAMPLE)], pl[pl.geo.isin(SAMPLE)]
    specs = [("(1) wage 2016, country and sector FE", p16, "ai ~ wage + C(geo) + C(nace_r2)"),
             ("(2) wage 2016, no FE", p16, "ai ~ wage"),
             ("(3) wage 2020, country and sector FE (paper: 2021)", p20, "ai ~ wage + C(geo) + C(nace_r2)"),
             ("(4) labour cost 2016, country and sector FE", pl, "ai ~ wage + C(geo) + C(nace_r2)")]
    res = {}
    for name, d, f in specs:
        r = fit(d, f, a.cluster)
        res[name] = r
        lines.append(f"{name}: slope {r.params['wage']:.3f} (se {r.bse['wage']:.3f}), intercept "
                     f"{r.params['Intercept']:.3f}, N {int(r.nobs)}, countries {d.geo.nunique()}, sectors "
                     f"{d.nace_r2.nunique()}")
    lines.append(f"Countries in the column (2) panel: {', '.join(sorted(p16.geo.unique()))}")
    lines.append(f"Sample countries not in it: {', '.join(g for g in SAMPLE if g not in set(p16.geo))}")
    lines.append(f"Non-sample countries in it: {', '.join(sorted(set(p16.geo) - set(SAMPLE))) or 'none'}")
    lines.append(f"Cluster: {a.cluster}")

    c2 = res["(2) wage 2016, no FE"]
    b0, b1 = c2.params["Intercept"], c2.params["wage"]
    # gate S3
    s3 = 0.42 <= b1 <= 0.62 and abs(int(c2.nobs) - 265) <= 15
    lines.append(f"Gate S3 (slope 0.42 to 0.62 and N within 15 of 265): {'passed' if s3 else 'FAILED'}")
    os.makedirs(OUT, exist_ok=True)
    tag = a.tag
    p16.to_csv(os.path.join(OUT, f"adoption_panel{tag}.csv"), index=False)
    if not s3 and not a.past_gate:
        with open(os.path.join(OUT, f"adoption_regression{tag}.txt"), "w") as f:
            f.write("\n".join(lines) + "\nSTOP S3: no prediction made (run with --past-gate for diagnostics)\n")
        print("\n".join(lines))
        sys.exit("STOP S3: adoption block missed; no prediction made")
    dest = OUT if s3 else os.path.join(OUT, "diagnostics-past-gate")
    os.makedirs(dest, exist_ok=True)

    # predictions
    w = wages("D111", a.wage_year)
    w = w[w.geo.isin(SAMPLE) & w.nace_r2.isin(SECTIONS)]
    na = national_accounts()
    cs = na.merge(w, on=["geo", "nace_r2"], how="left")
    cs["pred"] = b0 + b1 * cs.wage
    miss = cs[cs.pred.isna()]
    lines.append(f"Country-sections with value added but no {a.wage_year} wage (no prediction): "
                 f"{len(miss)}: {', '.join(miss.geo + '-' + miss.nace_r2)}")
    base = cs[(cs.nace_r2 != "O") & cs.pred.notna()]
    mean = float(np.average(base.pred, weights=base.B1G))
    lines.append(f"Value-added-weighted mean prediction, sections B to S excluding O, all countries: {mean:.2f} "
                 f"(paper 13.8)")
    cs["shifted"] = cs.pred - mean + TARGET
    cs["rescaled"] = cs.pred * TARGET / mean
    # economy-wide by country, sections B to S excluding O, value-added weights
    rows = []
    for g, d in cs[(cs.nace_r2 != "O") & cs.pred.notna()].groupby("geo"):
        rows.append({"geo": g, **{k: float(np.average(d[k], weights=d.B1G)) for k in ["pred", "shifted", "rescaled"]}})
    ctry = pd.DataFrame(rows)
    for g, p, s in [("BG", 4.0, 8.2), ("CH", 25.1, 29.3)]:
        r = ctry[ctry.geo == g].iloc[0]
        lines.append(f"{g} economy-wide: 2023 estimate {r.pred:.2f} (paper {p}), shifted {r.shifted:.2f} (paper {s})")
    if not s3:
        lines.append("Predictions above computed PAST THE GATE (S3 failed): diagnostics, not passed checks")
    cs.to_csv(os.path.join(dest, f"adoption_cs{tag}.csv"), index=False)
    ctry.to_csv(os.path.join(dest, f"adoption_country{tag}.csv"), index=False)
    with open(os.path.join(dest, f"adoption_regression{tag}.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
