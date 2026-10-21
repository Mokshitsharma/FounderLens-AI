# FounderLens AI

An AI data analyst for founders. Upload a business CSV to see a dataset overview and charts, then get
Gemini-written insights, risks and recommended actions.

Built with Streamlit, pandas, Plotly and the Gemini API.

## Run

```bash
pip install -r requirements.txt
set GOOGLE_API_KEY=your-key        # macOS/Linux: export GOOGLE_API_KEY=your-key
streamlit run app.py
```

Without `GOOGLE_API_KEY` the dataset overview still works; the AI analysis asks for the key.
