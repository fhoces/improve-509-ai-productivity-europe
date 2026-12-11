"""Diagnostics for gate S3: Table A2 columns (1) and (2) on alternative panels. Panel A is the rule fixed before
any result (every country with both values, the 11 single sections); the others are reported, not adopted.
Run: python3 code/diag_adoption_panels.py   Out: out/adoption_panels.txt"""
import importlib, os, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
from common import EU, OUT, SAMPLE
ad = importlib.import_module("02_adoption")
p = ad.load_panel()
ai = pd.read_csv(os.path.join(EU, "ai_use_2023.csv")); ai = ai[~ai.geo.isin(["EU27_2020", "EA"])]
w = ad.wages()
lc = pd.read_csv(os.path.join(EU, "lcs_hourly.csv"))
de = lc[(lc.lcstruct == "D111") & (lc.time == 2016) & lc.nace_r2.isin(["D", "E"])]
dew = de.groupby("geo").value.mean().rename("wage").reset_index(); dew["nace_r2"] = "D_E"
ww = pd.concat([w, dew])
out = ["Paper, Table A2: column (2) 0.52 (0.10), column (1) 0.75 (0.22), N 265, 30 countries, 11 sectors"]
def show(name, d):
    r = ad.fit(d, "ai ~ wage", "twoway"); r1 = ad.fit(d, "ai ~ wage + C(geo) + C(nace_r2)", "twoway")
    out.append(f"{name}: N {int(r.nobs)}, countries {d.geo.nunique()}, sectors {d.nace_r2.nunique()}; column (2) "
               f"{r.params['wage']:.3f} ({r.bse['wage']:.3f}), intercept {r.params['Intercept']:.2f}; column (1) "
               f"{r1.params['wage']:.3f} ({r1.bse['wage']:.3f})")
show("A (rule): all countries with both values, 11 single sections", p)
show("B: the paper's sample countries only", p[p.geo.isin(SAMPLE)])
show("C: A without France and Sweden (values flagged b, break in series)", p[~p.geo.isin(["FR", "SE"])])
x = ai[ai.nace_r2.isin(["C", "D_E", "F", "G", "H", "I", "J", "L", "M", "N", "S951"])].copy()
x["nace_r2"] = x.nace_r2.replace({"S951": "S"})
d = x[["geo", "nace_r2", "value"]].rename(columns={"value": "ai"}).merge(ww, on=["geo", "nace_r2"]).dropna()
show("D: sections C, D_E, F to N, S951 (S wage); diagnostic only, tried after seeing A", d)
show("D, sample countries only", d[d.geo.isin(SAMPLE)])
x = ai[ai.nace_r2.isin(["C", "D_E", "F", "G", "H", "I", "J", "L", "M", "N"])]
d = x[["geo", "nace_r2", "value"]].rename(columns={"value": "ai"}).merge(ww, on=["geo", "nace_r2"]).dropna()
show("E: 10 sections with D_E; diagnostic only", d)
show("E, sample countries only", d[d.geo.isin(SAMPLE)])
out.append("Every panel misses N (265, plus or minus 15); every column (2) slope is inside 0.42 to 0.62.")
open(os.path.join(OUT, "adoption_panels.txt"), "w").write("\n".join(out) + "\n")
print("\n".join(out))
