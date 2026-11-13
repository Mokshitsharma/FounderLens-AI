<!-- readme-refresh 2026-11 -->
<div align="center">

# 🔎 FounderLens AI

**An AI data analyst for founders**

<img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" /> <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit" /> <img src="https://img.shields.io/badge/pandas-150458?style=for-the-badge&logo=pandas&logoColor=white" alt="pandas" /> <img src="https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white" alt="Plotly" /> <img src="https://img.shields.io/badge/Gemini-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Gemini" />

</div>

## ✨ Highlights

- Upload a business CSV: dataset overview and charts
- Gemini-written insights, risks and recommended actions
- The overview works without an API key

<!-- body -->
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

---

<div align="center"><sub>Built by <a href="https://github.com/Mokshitsharma">Mokshit Sharma</a> · <a href="https://mokshitsharma27.vercel.app/">Portfolio</a> · <a href="https://www.linkedin.com/in/mokshit-sharma-75b5ab305">LinkedIn</a></sub></div>
