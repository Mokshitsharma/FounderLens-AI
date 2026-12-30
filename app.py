import os
from pathlib import Path

import plotly.express as px
import streamlit as st

import ai
import analysis
import pdf_report

SAMPLE = Path(__file__).parent / "samples" / "store_sales.csv"

st.set_page_config(page_title="FounderLens AI", page_icon="🔎", layout="wide")
st.title("FounderLens AI")
st.write("Upload your business data and see what is happening, what is risky and what to do next.")

left, right = st.columns(2)
upload = left.file_uploader("Your CSV file", type="csv")
earlier = right.file_uploader("An earlier file to compare with (optional)", type="csv")
use_sample = left.toggle("Use the sample store data", value=False, disabled=upload is not None)


@st.cache_data(show_spinner="Reading the file")
def read(data: bytes):
    return analysis.read_csv(data)


if upload is None and not use_sample:
    st.info("Upload a CSV, or switch on the sample data.")
    st.stop()

name = upload.name if upload else SAMPLE.name
try:
    df = read(upload.getvalue() if upload else SAMPLE.read_bytes())
    old = read(earlier.getvalue()) if earlier else None
except ValueError as error:
    st.error(str(error))
    st.stop()
report = analysis.analyse(df)

for column, (label, value) in zip(st.columns(4), (
    ("Rows", report.rows), ("Columns", report.columns), ("Empty cells", report.missing), ("Repeated rows", report.duplicates))):
    column.metric(label, f"{value:,}")

if report.monthly is not None or report.breakdown is not None:
    a, b = st.columns(2)
    if report.monthly is not None:
        a.plotly_chart(px.line(report.monthly, markers=True, title=f"{report.main} by month").update_layout(showlegend=False, xaxis_title=None, yaxis_title=None))
    if report.breakdown is not None:
        top = report.breakdown.head(10)[::-1]
        b.plotly_chart(px.bar(x=top.values, y=top.index.astype(str), orientation="h", title=f"{report.main} by {report.breakdown.index.name}").update_layout(xaxis_title=None, yaxis_title=None))

# The offline findings always show. Gemini's version replaces them when the founder asks for it.
key = f"insights-{hash(upload.getvalue() if upload else 'sample')}"
trends, risks, actions = report.of("trend"), report.of("risk"), report.actions
if os.getenv("GOOGLE_API_KEY"):
    if st.button("Explain with Gemini", help="Sends a summary (totals, group names and findings), never your rows"):
        with st.spinner("Asking Gemini"):
            try:
                st.session_state[key] = ai.explain(report)
            except Exception:
                st.warning("Gemini did not answer, so these are the built-in findings.")
else:
    st.caption("Set GOOGLE_API_KEY to also get an explanation written by Gemini.")
if key in st.session_state:
    written = st.session_state[key]
    trends, risks, actions = written.trends, written.risks, written.actions

for column, (title, lines) in zip(st.columns(3), (("What is happening", trends), ("Risks", risks), ("What to do next", actions))):
    column.subheader(title)
    for line in lines or ["Nothing stands out in this data."]:
        column.markdown("- " + line.replace("$", r"\$"))

st.download_button("Download the PDF report", pdf_report.build(name, report, trends, risks, actions), "founderlens-report.pdf", "application/pdf")

if old is not None:
    st.subheader("Compared with the earlier file")
    st.dataframe(analysis.compare(old, df), hide_index=True)

with st.expander("Look at the data"):
    st.dataframe(df.head(200))
    if report.measures:
        chosen = st.selectbox("Distribution of", report.measures)
        st.plotly_chart(px.histogram(df, x=chosen))
