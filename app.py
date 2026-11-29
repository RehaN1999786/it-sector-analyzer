"""
IT Sector Financial Analyzer: Streamlit web app
A Python-Based Analytical Study on the Financial Performance of the Indian IT Sector
(TCS, Infosys, Wipro and HCLTech), FY2021-FY2026

Run locally:  streamlit run app.py
"""
import pandas as pd
import plotly.express as px
import streamlit as st

import core

st.set_page_config(page_title="IT Sector Financial Analyzer", page_icon="📊", layout="wide")

C = core.COMPANIES
CMAP = core.COLORS


@st.cache_data
def load():
    return core.all_ratios()


df = load()


def show(fig, height=420):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=50, b=10),
                      legend=dict(orientation="h", y=-0.15, x=0.5, xanchor="center", title_text=""))
    st.plotly_chart(fig, use_container_width=True)


def fmt_table(t, digits=2):
    return t.round(digits)


def unit_of(ratio):
    return core.RATIOS[ratio][2]


# ------------------------------------------------------------------ sidebar
st.sidebar.title("📊 IT Sector Analyzer")
st.sidebar.caption("TCS · Infosys · Wipro · HCLTech\nFY2021 to FY2026")
page = st.sidebar.radio("Go to", ["Overview", "Ratio Explorer", "Company Profile", "Statistical Analysis",
                                  "Composite Ranking", "Data & Validation", "About"])
st.sidebar.markdown("---")
st.sidebar.caption("Data: consolidated financial statements (Screener.in), Rs. crore.\n\n"
                   "Built with Python · pandas · SciPy · Plotly · Streamlit")

# ------------------------------------------------------------------ Overview
if page == "Overview":
    st.title("Financial Performance of the Indian IT Sector")
    st.markdown("An interactive analysis of the four largest Indian IT services companies using **20 financial "
                "ratios**, statistical tests and a composite ranking, covering **FY2021 to FY2026**.")

    latest = df[df.Year == "FY26"].set_index("Company")
    prev = df[df.Year == "FY25"].set_index("Company")
    st.subheader("FY2026 snapshot")
    cols = st.columns(4)
    for col, c in zip(cols, C):
        with col:
            st.markdown(f"### {c}")
            st.metric("Revenue (Rs. cr)", f"{latest.loc[c, 'Revenue']:,.0f}",
                      f"{latest.loc[c, 'Revenue Growth %']:.1f}% YoY")
            st.metric("Net Profit (Rs. cr)", f"{latest.loc[c, 'Net Profit']:,.0f}",
                      f"{latest.loc[c, 'Net Profit Growth %']:.1f}% YoY")
            st.metric("Operating Margin", f"{latest.loc[c, 'Operating Profit Margin %']:.1f}%",
                      f"{latest.loc[c, 'Operating Profit Margin %'] - prev.loc[c, 'Operating Profit Margin %']:.1f} pts")
            st.metric("Return on Equity", f"{latest.loc[c, 'Return on Equity %']:.1f}%",
                      f"{latest.loc[c, 'Return on Equity %'] - prev.loc[c, 'Return on Equity %']:.1f} pts")

    left, right = st.columns(2)
    with left:
        fig = px.bar(df, x="Year", y="Revenue", color="Company", barmode="group",
                     color_discrete_map=CMAP, title="Revenue (Rs. crore)")
        show(fig)
    with right:
        fig = px.line(df, x="Year", y="Return on Equity %", color="Company", markers=True,
                      color_discrete_map=CMAP, title="Return on Equity (%)")
        show(fig)

    st.subheader("Key findings")
    m = df.groupby("Company").mean(numeric_only=True)
    g = core.cagr_table()
    st.markdown(f"""
- **TCS is the most profitable:** average operating margin **{m.loc['TCS', 'Operating Profit Margin %']:.1f}%** and ROE **{m.loc['TCS', 'Return on Equity %']:.1f}%**, driven by the highest margins and asset turnover (see DuPont analysis).
- **Infosys grew fastest:** revenue CAGR **{g.loc['Infosys', 'Revenue CAGR %']:.1f}%**, and it ranks narrowly first on the equally weighted composite ranking.
- **HCLTech** grew steadily with the best cash conversion, but its operating margin fell every year.
- **Wipro lagged** on almost every measure, with the lowest margins and returns.
- **All four are financially safe:** debt-equity is below 0.3 for every company in every year.
- **ANOVA** shows that the differences in margins, ROE, ROCE, asset turnover and current ratio are statistically significant (p < 0.05).
""")

# ------------------------------------------------------------------ Ratio Explorer
elif page == "Ratio Explorer":
    st.title("Ratio Explorer")
    c1, c2, c3 = st.columns([1, 2, 2])
    cats = list(dict.fromkeys(v[0] for v in core.RATIOS.values()))
    cat = c1.selectbox("Category", cats, index=cats.index("Profitability"))
    options = [r for r, v in core.RATIOS.items() if v[0] == cat]
    ratio = c2.selectbox("Ratio", options)
    comps = c3.multiselect("Companies", C, default=C)
    years = [core.fy(y) for y in core.STUDY_YEARS]
    y0, y1 = st.select_slider("Years", options=years, value=(years[0], years[-1]))
    chart = st.radio("Chart type", ["Line", "Bar"], horizontal=True)

    if not comps:
        st.warning("Select at least one company.")
        st.stop()

    sel = df[df.Company.isin(comps) & df.Year.between(y0, y1)]
    cat_, formula, unit, better = core.RATIOS[ratio]
    st.info(f"**Formula:** {ratio.replace(' %', '')} = {formula}   ·   **Unit:** {unit}   ·   "
            f"**{'Higher' if better else 'Lower'} is better**")

    if chart == "Line":
        fig = px.line(sel, x="Year", y=ratio, color="Company", markers=True, color_discrete_map=CMAP, title=ratio)
    else:
        fig = px.bar(sel, x="Year", y=ratio, color="Company", barmode="group", color_discrete_map=CMAP, title=ratio)
    show(fig, 460)

    p = core.pivot(sel, ratio, comps)
    table = p.copy()
    table.loc["Average"] = p.mean()
    st.dataframe(fmt_table(table), use_container_width=True)

    avg = p.mean().sort_values(ascending=not better)
    best, worst = avg.index[0], avg.index[-1]
    st.markdown(f"**Summary:** over {y0}–{y1}, **{best}** had the most favourable average ({avg.iloc[0]:.2f} {unit}) "
                f"and **{worst}** the least favourable ({avg.iloc[-1]:.2f} {unit}).")
    st.download_button("Download this table (CSV)", table.to_csv().encode(), file_name=f"{ratio}.csv", mime="text/csv")

# ------------------------------------------------------------------ Company Profile
elif page == "Company Profile":
    st.title("Company Profile")
    co = st.selectbox("Company", C)
    d = df[df.Company == co].set_index("Year").drop(columns="Company")
    peers = df.groupby("Company").mean(numeric_only=True)

    cols = st.columns(4)
    for col, r in zip(cols, ["Operating Profit Margin %", "Return on Equity %", "Total Asset Turnover", "Debt-Equity Ratio"]):
        avg_all = peers[r].mean()
        col.metric(f"{r.replace(' %', '')} (6-yr avg)", f"{peers.loc[co, r]:.2f}",
                   f"{peers.loc[co, r] - avg_all:+.2f} vs peer average",
                   delta_color="normal" if core.RATIOS[r][3] else "inverse")

    st.subheader("All ratios, FY2021 to FY2026")
    st.dataframe(fmt_table(d.T), use_container_width=True, height=740)

    st.subheader("Rank among the four companies (6-year average, 1 = best)")
    rank_rows = []
    for r, (cat, _, _, better) in core.RATIOS.items():
        if cat == "Size":
            continue
        rank = int(peers[r].rank(ascending=not better).loc[co])
        rank_rows.append({"Ratio": r, "Category": cat, "Value": round(peers.loc[co, r], 2), "Rank": rank})
    rk = pd.DataFrame(rank_rows)
    fig = px.bar(rk, x="Rank", y="Ratio", color="Category", orientation="h", title=f"{co}: rank on each ratio")
    fig.update_xaxes(range=[0, 4.2], dtick=1)
    fig.update_yaxes(autorange="reversed")
    show(fig, 560)

# ------------------------------------------------------------------ Statistical Analysis
elif page == "Statistical Analysis":
    st.title("Statistical Analysis")
    t1, t2, t3, t4 = st.tabs(["ANOVA", "Correlation", "Growth (CAGR)", "DuPont Analysis"])

    with t1:
        st.markdown("**One-way ANOVA** tests whether the mean of a ratio differs significantly among the four "
                    "companies. H0: all four companies have the same mean.")
        testable = [r for r, v in core.RATIOS.items() if v[0] != "Size"]
        r = st.selectbox("Ratio to test", testable, index=testable.index("Return on Equity %"))
        alpha = st.select_slider("Significance level (α)", options=[0.01, 0.05, 0.10], value=0.05)
        res = core.anova(df, r, alpha)
        a, b, c = st.columns(3)
        a.metric("F-statistic", f"{res['F']:.2f}")
        b.metric("p-value", f"{res['p']:.2e}" if res["p"] < 1e-4 else f"{res['p']:.4f}")
        c.metric("Degrees of freedom", f"{res['df_between']}, {res['df_within']}")
        if res["significant"]:
            st.success(f"p < {alpha}: **reject H0**. The companies differ significantly in {r}.")
        else:
            st.warning(f"p ≥ {alpha}: **do not reject H0**. No significant difference in {r}.")
        fig = px.box(df, x="Company", y=r, color="Company", points="all", color_discrete_map=CMAP,
                     title=f"Distribution of {r} (FY2021-FY2026)")
        show(fig)
        st.markdown("**Descriptive statistics**")
        st.dataframe(fmt_table(core.descriptive(df, r)), use_container_width=True)

    with t2:
        st.markdown("**Pearson correlation** between ratios, pooled across all 24 company-year observations.")
        default = ["Revenue Growth %", "Operating Profit Margin %", "Return on Equity %",
                   "Total Asset Turnover", "Debt-Equity Ratio", "CFO to Net Profit"]
        pick = st.multiselect("Ratios", [r for r in core.RATIOS if r not in ("Revenue", "Net Profit")], default=default)
        if len(pick) >= 2:
            cm = core.correlation(df, pick)
            fig = px.imshow(cm, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                            title="Correlation matrix", aspect="auto")
            show(fig, 560)
            st.caption("+1 = perfect positive relationship · 0 = none · -1 = perfect negative relationship")
        else:
            st.warning("Pick at least two ratios.")

    with t3:
        g = core.cagr_table()
        long = g.reset_index(names="Company").melt(id_vars="Company", var_name="Measure", value_name="CAGR %")
        fig = px.bar(long, x="Company", y="CAGR %", color="Measure", barmode="group",
                     title="Five-year compound annual growth rate, FY2021 to FY2026")
        show(fig)
        st.dataframe(fmt_table(g), use_container_width=True)
        st.caption("CAGR = (FY2026 value / FY2021 value)^(1/5) - 1")

    with t4:
        st.markdown("**ROE = Net Profit Margin × Asset Turnover × Equity Multiplier.** This shows whether returns "
                    "come from margins, from efficiency or from leverage.")
        dp = core.dupont()
        st.dataframe(fmt_table(dp), use_container_width=True)
        cols = st.columns(3)
        for col, k in zip(cols, ["Net Profit Margin %", "Asset Turnover (x)", "Equity Multiplier (x)"]):
            with col:
                fig = px.bar(dp.reset_index(names="Company"), x="Company", y=k, color="Company",
                             color_discrete_map=CMAP, title=k)
                fig.update_layout(showlegend=False)
                show(fig, 340)
        st.info("The equity multiplier is almost the same for all four companies, so the differences in ROE come "
                "from margins and asset turnover, not from borrowing.")

# ------------------------------------------------------------------ Composite Ranking
elif page == "Composite Ranking":
    st.title("Composite Ranking")
    st.markdown("Each company is ranked 1 (best) to 4 on the six-year average of each ratio. **Adjust the weights** "
                "to reflect what matters to you, for example profitability for an investor or safety for a lender.")
    preset = st.radio("Preset", ["Equal weights", "Profitability-focused", "Growth-focused", "Safety-focused", "Custom"],
                      horizontal=True)
    presets = {
        "Equal weights": {r: 1 for r in core.DEFAULT_RANK_RATIOS},
        "Profitability-focused": {r: (3 if r in ("Operating Profit Margin %", "Net Profit Margin %", "Return on Equity %",
                                                 "Return on Capital Employed %") else 1) for r in core.DEFAULT_RANK_RATIOS},
        "Growth-focused": {r: (5 if r == "Revenue Growth %" else 1) for r in core.DEFAULT_RANK_RATIOS},
        "Safety-focused": {r: (3 if r in ("Interest Coverage Ratio", "Debt-Equity Ratio", "CFO to Net Profit") else 1)
                           for r in core.DEFAULT_RANK_RATIOS},
    }
    base = presets.get(preset, presets["Equal weights"])
    weights = {}
    with st.expander("Weights", expanded=(preset == "Custom")):
        cols = st.columns(3)
        for i, r in enumerate(core.DEFAULT_RANK_RATIOS):
            weights[r] = cols[i % 3].slider(r, 0, 5, base[r], key=f"w_{preset}_{r}", disabled=(preset != "Custom"))
    rk = core.ranking(df, weights)
    if rk is None:
        st.warning("Give at least one ratio a weight above zero.")
        st.stop()
    winner = rk.index[0]
    st.success(f"🏆 **{winner}** ranks first with a weighted average rank of {rk.iloc[0]['Weighted Average Rank']:.2f}.")
    plot = rk.reset_index(names="Company")
    fig = px.bar(plot, x="Weighted Average Rank", y="Company", orientation="h", color="Company",
                 color_discrete_map=CMAP, title="Weighted average rank (lower = better)", text_auto=".2f")
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(showlegend=False)
    show(fig, 340)
    st.dataframe(rk.round(2), use_container_width=True)

# ------------------------------------------------------------------ Data & Validation
elif page == "Data & Validation":
    st.title("Data & Validation")
    v = core.validate()
    if v["All passed"].all():
        st.success(f"All {len(v)} company-year records passed every integrity check.")
    else:
        st.error("Some records failed the integrity checks. See the table below.")
    with st.expander("Integrity check details"):
        st.dataframe(v, use_container_width=True, hide_index=True)

    co = st.selectbox("Source data for", C)
    raw = core.raw_table(co)
    st.dataframe(raw, use_container_width=True, height=800)
    st.download_button(f"Download {co} source data (CSV)", raw.to_csv().encode(), file_name=f"{co}_source_data.csv",
                       mime="text/csv")
    st.download_button("Download all computed ratios (CSV)", df.round(4).to_csv(index=False).encode(),
                       file_name="all_ratios.csv", mime="text/csv")

# ------------------------------------------------------------------ About
else:
    st.title("About this project")
    st.markdown("""
**Title:** A Python-Based Analytical Study on the Financial Performance of the Indian IT Sector
(TCS, Infosys, Wipro and HCLTech) Using Key Financial Ratios

**Programme:** Master of Computer Applications, Semester IV Research Project, Jain Online (Deemed-to-be University)

**Author:** Rehan

### Methodology
- **Research design:** descriptive and analytical, based on secondary data
- **Data:** consolidated financial statements FY2020 to FY2026 (FY2020 used only as the growth base year), from Screener.in, cross-checked with annual reports
- **Sample:** the four largest Indian IT services companies by revenue (purposive sampling)
- **Tools:** 20 financial ratios, CAGR, descriptive statistics, one-way ANOVA, Pearson correlation, DuPont analysis and a weighted composite ranking

### How the app works
| Layer | File | Role |
|---|---|---|
| Data | `data/raw.py` | Source figures for each company and year |
| Engine | `core.py` | Validation, ratio computation and statistics (pandas, NumPy, SciPy) |
| Interface | `app.py` | Interactive web pages and charts (Streamlit, Plotly) |

### Limitations
The current ratio is approximated from the summarised balance sheet, ratios use year-end balances,
and the sample covers four companies over six years.
""")
