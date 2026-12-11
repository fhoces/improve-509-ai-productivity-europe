"""Occupation exposure to AI on ISCO-08 codes (Misch, Park, Pizzinelli and Sher 2025, Appendix 2).

Path: O*NET-SOC 2019 (Eloundou et al.) or SOC 2018 (Acemoglu 2024) -> SOC 2018 -> SOC 2010 (BLS crosswalk)
-> ISCO-08 4-digit (ISCO-SOC crosswalk), many-to-one matches averaged by simple means (paper: "Many-to-one
matches are averaged using simple means"). Then ISCO 3-, 2- and 1-digit groups.

Measures: elo_alpha, elo_beta, elo_gamma (Eloundou et al., machine-scored dv_rating_*), ace (Acemoglu 2024
occupation exposure, column "automation" of the author's package, occ_exposure.csv).

Switch --groups:  flat (default) = a 3/2/1-digit group is the simple mean of its 4-digit codes;
                  nested = 3-digit is the mean of 4-digit codes, 2-digit the mean of 3-digit means,
                  1-digit the mean of 2-digit means.

Run: python3 code/01_exposure.py [--groups flat|nested]
Out: out/exposure_isco_<groups>.csv (measure, digits, isco, value, n4) and out/exposure_hops.txt (match counts)
"""
import argparse, os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN = os.path.join(ROOT, "inputs", "disk")
OUT = os.path.join(ROOT, "out")


def load_crosswalks():
    xs = pd.read_excel(os.path.join(IN, "soc_2010_to_2018_crosswalk.xlsx"), "Sorted by 2010", header=8, dtype=str)
    xs.columns = ["soc10", "soc10_title", "soc18", "soc18_title"]
    xs = xs.dropna(subset=["soc10", "soc18"])
    for c in ("soc10", "soc18"):
        xs[c] = xs[c].str.strip()
    xi = pd.read_excel(os.path.join(IN, "isco_soc_crosswalk.xlsx"), "ISCO-08 to 2010 SOC", dtype=str)
    xi.columns = ["isco4", "isco_title", "soc10", "soc10_title"]
    xi = xi.dropna(subset=["isco4", "soc10"])
    xi["isco4"] = xi["isco4"].str.strip()
    # two rows carry a 3-digit group code (211, 315) instead of a unit group: keep them in their group as the
    # nonstandard 4-digit code <group>0 (2110, 3150), so they count in groups 211 and 315 and above, not elsewhere
    short = xi["isco4"].str.len() == 3
    xi.loc[short, "isco4"] = xi.loc[short, "isco4"] + "0"
    assert (xi["isco4"].str.len() == 4).all()
    xi["soc10"] = xi["soc10"].str.strip()
    return xs, xi


def occupation_measures():
    elo = pd.read_csv(os.path.join(IN, "eloundou_occ_level.csv"))
    assert len(elo) == 923 and "dv_rating_beta" in elo.columns
    elo["soc18"] = elo["O*NET-SOC Code"].str[:7]
    e = elo.groupby("soc18")[["dv_rating_alpha", "dv_rating_beta", "dv_rating_gamma"]].mean()
    e.columns = ["elo_alpha", "elo_beta", "elo_gamma"]
    ace = pd.read_csv(os.path.join(IN, "acemoglu_occ_exposure.csv"), index_col=0)
    a = ace.groupby(ace["OCC_CODE"].str.strip())[["automation"]].mean().rename(columns={"automation": "ace"})
    return e, a


def to_isco(series_by_soc18, xs, xi, name, hops):
    s = series_by_soc18.dropna()
    m1 = xs.merge(s.rename("v"), left_on="soc18", right_index=True, how="inner")
    soc10 = m1.groupby("soc10")["v"].mean()
    m2 = xi.merge(soc10.rename("v"), left_on="soc10", right_index=True, how="inner")
    isco4 = m2.groupby("isco4")["v"].mean()
    hops.append(f"{name}: {len(s)} SOC 2018 codes with a value; {s.index.isin(xs.soc18).sum()} found in the BLS "
                f"crosswalk; {soc10.size} SOC 2010 codes reached of {xs.soc10.nunique()}; "
                f"{soc10.index.isin(xi.soc10).sum()} of them in the ISCO crosswalk; {isco4.size} ISCO 4-digit codes "
                f"with a value of {xi.isco4.nunique()} in the crosswalk")
    missing = sorted(set(xi.isco4) - set(isco4.index))
    hops.append(f"{name}: ISCO 4-digit codes with no value: {', '.join(missing) if missing else 'none'}")
    return isco4


def groups(isco4, how):
    rows = [(4, k, v, 1) for k, v in isco4.items()]
    df = pd.DataFrame({"isco4": isco4.index, "v": isco4.values})
    if how == "flat":
        for d in (3, 2, 1):
            g = df.groupby(df.isco4.str[:d])["v"].agg(["mean", "size"])
            rows += [(d, k, r["mean"], int(r["size"])) for k, r in g.iterrows()]
    else:
        cur = df.rename(columns={"isco4": "code"})
        for d in (3, 2, 1):
            g = cur.groupby(cur.code.str[:d])["v"].agg(["mean", "size"])
            rows += [(d, k, r["mean"], int(r["size"])) for k, r in g.iterrows()]
            cur = pd.DataFrame({"code": g.index, "v": g["mean"].values})
    return pd.DataFrame(rows, columns=["digits", "isco", "value", "n_below"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--groups", choices=["flat", "nested"], default="flat")
    args = ap.parse_args()
    xs, xi = load_crosswalks()
    e, a = occupation_measures()
    hops, frames = [], []
    for col in ["elo_alpha", "elo_beta", "elo_gamma"]:
        g = groups(to_isco(e[col], xs, xi, col, hops), args.groups)
        g.insert(0, "measure", col)
        frames.append(g)
    g = groups(to_isco(a["ace"], xs, xi, "ace", hops), args.groups)
    g.insert(0, "measure", "ace")
    frames.append(g)
    out = pd.concat(frames)
    os.makedirs(OUT, exist_ok=True)
    out.to_csv(os.path.join(OUT, f"exposure_isco_{args.groups}.csv"), index=False)
    n3 = out[(out.digits == 3)].groupby("measure").size().to_dict()
    pref = sorted(set(xi.isco4.str[:3]))
    have = set(out[(out.digits == 3) & (out.measure == "elo_beta")].isco)
    hops.append(f"Crosswalk: {xi.isco4.nunique()} 4-digit codes (2110 and 3150 stand for rows coded at the group "
                f"level, 211 and 315), {len(pref)} distinct 3-digit prefixes (ISCO-08 has 130 minor groups)")
    hops.append(f"ISCO 3-digit groups with a value, by measure: {n3}; prefixes with no value: "
                f"{', '.join(p for p in pref if p not in have)} (the paper: exposure available at the 3-digit level)")
    with open(os.path.join(OUT, "exposure_hops.txt"), "w") as f:
        f.write("\n".join(hops) + "\n")
    print("\n".join(hops))


if __name__ == "__main__":
    main()
