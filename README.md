<!-- readme-refresh 2026-11 -->
<div align="center">

# 🔎 FounderLens AI

**An AI data analyst for founders**

<img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" /> <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit" /> <img src="https://img.shields.io/badge/pandas-150458?style=for-the-badge&logo=pandas&logoColor=white" alt="pandas" /> <img src="https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white" alt="Plotly" /> <img src="https://img.shields.io/badge/Gemini-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Gemini" />

</div>

<!-- headline -->
- Any CSV to trends, risks and an action list in seconds, with or without an AI key
- PDF report, comparison with an earlier file, and **13** automated tests

[**Research notes**](docs/RESEARCH_NOTES.md)
<!-- /headline -->

## Problem statement

Early-stage founders have business data in spreadsheets but no analyst to turn it into decisions. Generic BI
tools need set-up time and still leave the "so what?" to the founder.

## Solution

Upload a CSV and FounderLens finds the main measure, the date and the groups by itself, then tells the founder what is
happening, what is risky and what to do next. A Gemini key adds a written explanation; nothing depends on it.

## ✨ Highlights

- **Reads real files**: ₹1,20,000, (300), 25/04/2026, semicolons and Windows encoding are all understood
- **Finds**: month-on-month change, best month, share of the top product or customer, linked measures, unusual rows,
  empty fields and repeated rows, each with an action
- **Avoids false alarms**: a month that is not over yet is not reported as a fall
- **Explains with Gemini**, which gets only totals, group names and findings, never your rows
- **PDF report** and a side-by-side comparison with an earlier file

## Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

Switch on "Use the sample store data" to try it. For Gemini, set `GOOGLE_API_KEY` first (and `GEMINI_MODEL` to choose
a model). Tests: `pip install -r requirements-dev.txt && pytest`.

## Architecture

```
CSV -> analysis.py: repair numbers and dates -> find measure, date, groups -> findings and actions
    -> app.py: charts, comparison           -> pdf_report.py: one PDF
    -> ai.py: summary only -> Gemini -> checked JSON (falls back to the built-in findings)
```

## Tech stack

Python, Streamlit, pandas, Plotly, Matplotlib, ReportLab, Pydantic, Google Gemini API, pytest.

---

<div align="center"><sub>Built by <a href="https://github.com/Mokshitsharma">Mokshit Sharma</a> · <a href="https://mokshitsharma27.vercel.app/">Portfolio</a> · <a href="https://www.linkedin.com/in/mokshit-sharma-75b5ab305">LinkedIn</a></sub></div>

<!-- 8-layer -->
