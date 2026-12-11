"""Shared loaders: sample countries, sections, national accounts (value added and compensation by NACE section)."""
import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EU = os.path.join(ROOT, "inputs", "eurostat")
OUT = os.path.join(ROOT, "out")

# 31 countries of the paper (Appendix 1): EU27, Iceland, Norway, Switzerland, UK. Eurostat codes.
SAMPLE = ["BE", "BG", "CZ", "DK", "DE", "EE", "IE", "EL", "ES", "FR", "HR", "IT", "CY", "LV", "LT", "LU", "HU",
          "MT", "NL", "AT", "PL", "PT", "RO", "SI", "SK", "FI", "SE", "IS", "NO", "CH", "UK"]
# all sections except A (agriculture), T (households as employers), U (extraterritorial) (paper, Appendix 1)
SECTIONS = list("BCDEFGHIJKLMNOPQRS")
# the 11 sections of the AI-use table (2023) that are single NACE sections
AI_SECTIONS = ["C", "D", "E", "F", "G", "H", "I", "J", "L", "M", "N"]
# national accounts year: 2023, UK 2019 (paper, Appendix 1)
NA_YEAR = {g: 2023 for g in SAMPLE}
NA_YEAR["UK"] = 2019


def eur_rate(cur, year):
    r = pd.read_csv(os.path.join(EU, "eur_rates.csv"))
    return float(r[(r.currency == cur) & (r.time == year)].value.iloc[0])


def national_accounts():
    """Value added (B1G) and compensation of employees (D1), million euro, by country and section.
    Eurostat nama_10_a64; the UK from the OECD (Eurostat no longer carries it), GBP converted at the 2019
    average rate (shares within the UK do not depend on the rate)."""
    v = pd.read_csv(os.path.join(EU, "va_comp.csv"))
    v = v[v.nace_r2.isin(SECTIONS) & v.geo.isin(SAMPLE)]
    v = v[v.apply(lambda r: r.time == NA_YEAR[r.geo], axis=1)]
    na = v.pivot_table(index=["geo", "nace_r2"], columns="na_item", values="value").reset_index()
    uk = pd.read_csv(os.path.join(EU, "oecd_uk_va_2019.csv"))
    uk = uk[(uk.SECTOR == "S1") & (uk.PRICE_BASE == "V") & uk.TRANSACTION.isin(["B1G", "D1"])
            & uk.ACTIVITY.isin(SECTIONS)]
    uk = uk.pivot_table(index="ACTIVITY", columns="TRANSACTION", values="OBS_VALUE").reset_index()
    rate = eur_rate("GBP", 2019)
    uk = pd.DataFrame({"geo": "UK", "nace_r2": uk.ACTIVITY, "B1G": uk.B1G / rate, "D1": uk.D1 / rate})
    na = pd.concat([na[na.geo != "UK"], uk], ignore_index=True)
    na = na.dropna(subset=["B1G", "D1"])
    na = na[na.B1G > 0]
    na["ls"] = na.D1 / na.B1G
    return na[["geo", "nace_r2", "B1G", "D1", "ls"]]
