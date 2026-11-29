# IT Sector Financial Analyzer

Interactive web app for the research project *"A Python-Based Analytical Study on the Financial Performance of the Indian IT Sector (TCS, Infosys, Wipro and HCLTech) Using Key Financial Ratios"*, covering FY2021 to FY2026.

## Pages
- **Overview**: FY2026 snapshot and key findings
- **Ratio Explorer**: any of the 20 ratios, filtered by company and year, shown as a line or bar chart, with CSV download
- **Company Profile**: all ratios for one company and its rank against peers
- **Statistical Analysis**: ANOVA, correlation heat map, CAGR and DuPont analysis
- **Composite Ranking**: adjustable weights and presets
- **Data & Validation**: integrity checks and source data

## Project structure
```
app.py          # web interface (Streamlit + Plotly)
core.py         # calculation engine (pandas, NumPy, SciPy)
data/raw.py     # source financial data (Rs. crore)
requirements.txt
```

## Run locally
```
pip install -r requirements.txt
streamlit run app.py
```

## Deploy free on Streamlit Community Cloud
1. Push this folder to a public GitHub repository.
2. Go to https://share.streamlit.io and sign in with GitHub.
3. Click **Create app**, choose the repository and branch, and set the main file to `app.py`.
4. Under **Advanced settings**, choose **Python 3.12**.
5. Click **Deploy**. You get a public link like `https://<name>.streamlit.app`.
