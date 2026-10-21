import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import google.generativeai as genai
import json
import os

from prompts import analyst_prompt

# ------------------ PAGE CONFIG ------------------
st.set_page_config(
    page_title="FounderLens AI",
    page_icon="📊",
    layout="wide"
)

# ------------------ STYLING ------------------
st.markdown("""
<style>
.main {background-color: #f9fafb;}
h1, h2, h3 {color: #111827;}
div[data-testid="stMetric"] {
    background-color: #ffffff;
    padding: 15px;
    border-radius: 10px;
    box-shadow: 0px 2px 8px rgba(0,0,0,0.05);
}
</style>
""", unsafe_allow_html=True)

# ------------------ HEADER ------------------
st.title("📊 FounderLens AI")
st.subheader("Your AI Data Analyst for Smart Business Decisions")

st.markdown(
    "> Upload your business data and get **clear insights, risks, and actions** — no analyst needed."
)

# ------------------ GEMINI SETUP ------------------
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
model = genai.GenerativeModel("gemini-3-pro")

# ------------------ FILE UPLOAD ------------------
uploaded_file = st.file_uploader(
    "📂 Upload your CSV file",
    type=["csv"]
)

if uploaded_file:
    df = pd.read_csv(uploaded_file)

    # ------------------ DATA PREVIEW ------------------
    st.markdown("## 🔍 Dataset Overview")
    col1, col2, col3 = st.columns(3)

    col1.metric("Rows", df.shape[0])
    col2.metric("Columns", df.shape[1])
    col3.metric("Missing Cells", int(df.isnull().sum().sum()))

    st.dataframe(df.head(), use_container_width=True)

    # ------------------ DATA SUMMARY ------------------
    summary = {
        "rows": df.shape[0],
        "columns": df.shape[1],
        "column_names": list(df.columns),
        "missing_values": df.isnull().sum().to_dict(),
        "numeric_summary": df.describe().to_dict()
    }

    # ------------------ VISUALIZATION ------------------
    st.markdown("## 📈 Quick Visual Insights")

    numeric_cols = df.select_dtypes(include=np.number).columns.tolist()

    if numeric_cols:
        selected_col = st.selectbox(
            "Select a numeric column to visualize",
            numeric_cols
        )

        fig = px.histogram(
            df,
            x=selected_col,
            title=f"Distribution of {selected_col}",
            template="simple_white"
        )
        st.plotly_chart(fig, use_container_width=True)

    # ------------------ GEMINI ANALYSIS ------------------
    st.markdown("## 🧠 AI Business Analysis")

    if st.button("🚀 Analyze My Business Data"):
        if not os.getenv("GOOGLE_API_KEY"):
            st.warning("Set GOOGLE_API_KEY to get AI insights.")
            st.stop()
        with st.spinner("Gemini is analyzing your data..."):
            prompt = analyst_prompt(summary)
            response = model.generate_content(prompt)

        try:
            insights = json.loads(response.text)

            # ------------------ RESULTS ------------------
            colA, colB = st.columns(2)

            with colA:
                st.markdown("### 📊 Key Trends")
                for trend in insights["trends"]:
                    st.success(trend)

            with colB:
                st.markdown("### ⚠️ Risks & Anomalies")
                for issue in insights["anomalies"]:
                    st.warning(issue)

            st.markdown("### 🚀 Recommended Actions")
            for rec in insights["recommendations"]:
                st.info(rec)

        except Exception as e:
            st.error("Something went wrong while analyzing. Try another dataset.")
            st.code(response.text)

# ------------------ FOOTER ------------------
st.markdown("---")
st.markdown(
    "Built with ❤️ using **Gemini 3 Pro** | Designed for founders, not analysts"
)
