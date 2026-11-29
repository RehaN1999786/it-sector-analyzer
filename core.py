"""
Calculation engine for the IT Sector Financial Analysis app.
Pure pandas / NumPy / SciPy, with no web code, so it can be tested on its own.
"""
import numpy as np
import pandas as pd
from scipy import stats

from data.raw import D, YEARS

COMPANIES = ["TCS", "Infosys", "Wipro", "HCLTech"]
COLORS = {"TCS": "#1f4e79", "Infosys": "#2e8b57", "Wipro": "#c0504d", "HCLTech": "#e69f00"}
STUDY_YEARS = [y for y in YEARS if y >= 2021]  # FY2021-FY2026; FY2020 is the growth base year


def fy(y):
    return f"FY{str(y)[2:]}"


# name: (category, formula, unit, higher_is_better)
RATIOS = {
    "Revenue": ("Size", "Revenue from operations", "Rs. crore", True),
    "Net Profit": ("Size", "Profit after tax", "Rs. crore", True),
    "Revenue Growth %": ("Growth", "(Revenue this year - last year) / last year x 100", "%", True),
    "Net Profit Growth %": ("Growth", "(Net profit this year - last year) / last year x 100", "%", True),
    "Operating Profit Margin %": ("Profitability", "Operating Profit / Revenue x 100", "%", True),
    "Net Profit Margin %": ("Profitability", "Net Profit / Revenue x 100", "%", True),
    "Expense to Revenue %": ("Profitability", "Operating Expenses / Revenue x 100", "%", False),
    "Return on Equity %": ("Profitability", "Net Profit / (Equity Capital + Reserves) x 100", "%", True),
    "Return on Capital Employed %": ("Profitability", "(PBT + Interest) / (Equity + Reserves + Borrowings) x 100", "%", True),
    "Return on Assets %": ("Profitability", "Net Profit / Total Assets x 100", "%", True),
    "Current Ratio (approx.)": ("Liquidity", "Other (mainly current) Assets / Other (mainly current) Liabilities", "times", True),
    "Debt-Equity Ratio": ("Solvency", "Borrowings / Shareholders' Funds", "times", False),
    "Interest Coverage Ratio": ("Solvency", "(PBT + Interest) / Interest", "times", True),
    "Proprietary Ratio": ("Solvency", "Shareholders' Funds / Total Assets", "times", True),
    "Total Asset Turnover": ("Efficiency", "Revenue / Total Assets", "times", True),
    "Fixed Asset Turnover": ("Efficiency", "Revenue / Net Fixed Assets", "times", True),
    "Earnings Per Share (Rs)": ("Shareholder", "As reported", "Rs.", True),
    "Dividend Payout %": ("Shareholder", "Dividend / Net Profit x 100", "%", True),
    "CFO to Net Profit": ("Cash Flow", "Cash Flow from Operations / Net Profit", "times", True),
    "CFO to Revenue %": ("Cash Flow", "Cash Flow from Operations / Revenue x 100", "%", True),
}

RAW_LABELS = {
    "Sales": "Revenue", "Expenses": "Expenses", "OP": "Operating Profit", "OtherInc": "Other Income",
    "Interest": "Interest", "Dep": "Depreciation", "PBT": "Profit Before Tax", "NP": "Net Profit",
    "EPS": "EPS (Rs.)", "DPR": "Dividend Payout %", "EqCap": "Equity Capital", "Reserves": "Reserves",
    "Borrow": "Borrowings", "OthLiab": "Other Liabilities", "TotAssets": "Total Assets",
    "FixedA": "Fixed Assets", "CWIP": "CWIP", "Invest": "Investments", "OthAssets": "Other Assets",
    "CFO": "Cash from Operations", "CFI": "Cash from Investing", "CFF": "Cash from Financing",
}


def _arr(co):
    return {k: np.array(v, dtype=float) for k, v in D[co].items()}


def compute_company(co):
    d = _arr(co)
    nw = d["EqCap"] + d["Reserves"]
    ebit = d["PBT"] + d["Interest"]
    r = pd.DataFrame(index=YEARS)
    r["Revenue"] = d["Sales"]
    r["Net Profit"] = d["NP"]
    r["Revenue Growth %"] = pd.Series(d["Sales"], index=YEARS).pct_change() * 100
    r["Net Profit Growth %"] = pd.Series(d["NP"], index=YEARS).pct_change() * 100
    r["Operating Profit Margin %"] = d["OP"] / d["Sales"] * 100
    r["Net Profit Margin %"] = d["NP"] / d["Sales"] * 100
    r["Expense to Revenue %"] = d["Expenses"] / d["Sales"] * 100
    r["Return on Equity %"] = d["NP"] / nw * 100
    r["Return on Capital Employed %"] = ebit / (nw + d["Borrow"]) * 100
    r["Return on Assets %"] = d["NP"] / d["TotAssets"] * 100
    r["Current Ratio (approx.)"] = d["OthAssets"] / d["OthLiab"]
    r["Debt-Equity Ratio"] = d["Borrow"] / nw
    r["Interest Coverage Ratio"] = ebit / d["Interest"]
    r["Proprietary Ratio"] = nw / d["TotAssets"]
    r["Total Asset Turnover"] = d["Sales"] / d["TotAssets"]
    r["Fixed Asset Turnover"] = d["Sales"] / d["FixedA"]
    r["Earnings Per Share (Rs)"] = d["EPS"]
    r["Dividend Payout %"] = d["DPR"]
    r["CFO to Net Profit"] = d["CFO"] / d["NP"]
    r["CFO to Revenue %"] = d["CFO"] / d["Sales"] * 100
    r = r.loc[STUDY_YEARS]
    r.insert(0, "Company", co)
    r.insert(0, "Year", [fy(y) for y in r.index])
    return r.reset_index(drop=True)


def all_ratios():
    """Long table: one row per company-year, one column per ratio."""
    return pd.concat([compute_company(c) for c in COMPANIES], ignore_index=True)


def pivot(df, ratio, companies=None):
    """Years as rows, companies as columns."""
    companies = companies or COMPANIES
    p = df.pivot(index="Year", columns="Company", values=ratio)
    return p[[c for c in companies if c in p.columns]]


def validate():
    """Integrity checks on every company-year record. Returns a DataFrame of results."""
    rows = []
    for co in COMPANIES:
        d = D[co]
        for i, y in enumerate(YEARS):
            liab = d["EqCap"][i] + d["Reserves"][i] + d["Borrow"][i] + d["OthLiab"][i]
            assets = d["FixedA"][i] + d["CWIP"][i] + d["Invest"][i] + d["OthAssets"][i]
            op = d["Sales"][i] - d["Expenses"][i]
            pbt = d["OP"][i] + d["OtherInc"][i] - d["Interest"][i] - d["Dep"][i]
            checks = {
                "Liabilities = Total Assets": abs(liab - d["TotAssets"][i]) <= 2,
                "Assets add up": abs(assets - d["TotAssets"][i]) <= 2,
                "Revenue - Expenses = Operating Profit": abs(op - d["OP"][i]) <= 2,
                "Operating Profit reconciles to PBT": abs(pbt - d["PBT"][i]) <= 2,
            }
            rows.append({"Company": co, "Year": fy(y), **checks, "All passed": all(checks.values())})
    return pd.DataFrame(rows)


def raw_table(co):
    t = pd.DataFrame({fy(y): [D[co][k][i] for k in RAW_LABELS] for i, y in enumerate(YEARS)},
                     index=list(RAW_LABELS.values()))
    t.index.name = "Item (Rs. crore)"
    return t


def cagr_table():
    first, last, n = YEARS.index(2021), len(YEARS) - 1, len(YEARS) - 1 - YEARS.index(2021)
    out = {}
    for c in COMPANIES:
        d = D[c]
        out[c] = {k: ((d[f][last] / d[f][first]) ** (1 / n) - 1) * 100
                  for k, f in [("Revenue CAGR %", "Sales"), ("Net Profit CAGR %", "NP"), ("EPS CAGR %", "EPS")]}
    return pd.DataFrame(out).T


def anova(df, ratio, alpha=0.05):
    groups = [df[df.Company == c][ratio].dropna().values for c in COMPANIES]
    f, p = stats.f_oneway(*groups)
    return {"F": float(f), "p": float(p), "df_between": len(groups) - 1,
            "df_within": sum(len(g) for g in groups) - len(groups),
            "significant": bool(p < alpha)}


def descriptive(df, ratio):
    g = df.groupby("Company")[ratio]
    t = pd.DataFrame({"Mean": g.mean(), "Std. Dev.": g.std(), "Min": g.min(), "Max": g.max()}).loc[COMPANIES]
    t["CV %"] = t["Std. Dev."] / t["Mean"].abs() * 100
    return t


def correlation(df, ratios):
    return df[ratios].dropna().corr()


def dupont():
    rows = {}
    for c in COMPANIES:
        d = _arr(c)
        nw = d["EqCap"] + d["Reserves"]
        npm, ato, em = d["NP"] / d["Sales"], d["Sales"] / d["TotAssets"], d["TotAssets"] / nw
        s = slice(YEARS.index(2021), None)
        rows[c] = {"Net Profit Margin %": npm[s].mean() * 100, "Asset Turnover (x)": ato[s].mean(),
                   "Equity Multiplier (x)": em[s].mean(), "ROE %": (npm * ato * em)[s].mean() * 100}
    return pd.DataFrame(rows).T


DEFAULT_RANK_RATIOS = ["Revenue Growth %", "Operating Profit Margin %", "Net Profit Margin %",
                       "Return on Equity %", "Return on Capital Employed %", "Total Asset Turnover",
                       "Interest Coverage Ratio", "Debt-Equity Ratio", "CFO to Net Profit"]


def ranking(df, weights):
    """weights: {ratio: weight}. Ranks companies 1 (best) to 4 on the six-year mean of each ratio,
    then takes the weighted average rank. Lower is better."""
    weights = {k: v for k, v in weights.items() if v > 0}
    if not weights:
        return None
    means = df.groupby("Company")[list(weights)].mean().loc[COMPANIES]
    ranks = pd.DataFrame({r: means[r].rank(ascending=not RATIOS[r][3]) for r in weights})
    total = sum(weights.values())
    ranks["Weighted Average Rank"] = sum(ranks[r] * w for r, w in weights.items()) / total
    ranks["Overall Position"] = ranks["Weighted Average Rank"].rank(method="min").astype(int)
    return ranks.sort_values("Weighted Average Rank")
