import io
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from pypdf import PdfReader
from streamlit.testing.v1 import AppTest

import ai
import analysis
import pdf_report

ROOT = Path(__file__).parents[1]
SAMPLE = (ROOT / "samples" / "store_sales.csv").read_bytes()


def frame(text: str) -> pd.DataFrame:
    return analysis.read_csv(text.encode())


def test_money_dates_and_codes_are_read_correctly():
    df = frame("Date;Amount;Loss;Code;Phone\n03/04/2026;₹1,20,000;(300);007;+919876543210\n25/04/2026;$45.50;20;012;+919876543211\n")
    assert df["Amount"].tolist() == [120000, 45.5]
    assert df["Loss"].tolist() == [-300, 20]
    assert df["Date"].dt.month.tolist() == [4, 4]
    assert df["Phone"][0] == "+919876543210"


def test_iso_and_month_first_dates():
    assert frame("d,x\n2026-03-04,1\n2026-03-25,2\n")["d"].dt.month.tolist() == [3, 3]
    assert frame("d,x\n03/04/2026,1\n03/25/2026,2\n")["d"].dt.month.tolist() == [3, 3]


@pytest.mark.parametrize("bad", ["", "a,b\n", "\n\n"])
def test_empty_files_get_a_clear_message(bad):
    with pytest.raises(ValueError):
        frame(bad)


def test_sample_report():
    report = analysis.analyse(analysis.read_csv(SAMPLE))
    assert (report.main, report.date, report.duplicates) == ("Sales", "Date", 1)
    assert report.breakdown.index.name == "Product"
    assert report.breakdown.sum() == pytest.approx(report.monthly.sum())
    assert report.of("trend") and report.of("risk") and report.actions


def test_a_fall_is_a_risk_and_an_unfinished_month_is_not():
    rows = "".join(f"2026-0{m}-{d:02d},{s}\n" for m, s in ((1, 100), (2, 50)) for d in range(1, 29))
    fall = analysis.analyse(frame("day,sales\n" + rows))
    assert any("50% down" in t for t in fall.of("risk"))
    march = analysis.analyse(frame("day,sales\n" + rows.replace(",50", ",100") + "2026-03-01,100\n"))
    assert not march.of("risk")


def test_one_big_customer_is_a_risk():
    report = analysis.analyse(frame("client,revenue\n" + "A,900\nA,800\nB,50\nC,40\n"))
    assert "A brings 95% of revenue" in report.of("risk")[0]


def test_ids_are_not_measures_and_text_only_files_work():
    assert analysis.analyse(frame("order_id,price\n1,5\n2,6\n")).measures == ["price"]
    assert analysis.analyse(frame("a,b\nx,y\nz,w\n")).main is None


def test_compare_uses_totals_and_averages():
    table = analysis.compare(frame("sales,price\n10,5\n20,7\n"), frame("sales,price\n40,5\n20,9\n")).set_index("Measure")
    assert table.loc["sales (total)", "Change %"] == 100
    assert table.loc["price (average)", "This file"] == 7


def test_pdf_has_the_findings_and_the_rupee_sign():
    report = analysis.analyse(analysis.read_csv(SAMPLE))
    data = pdf_report.build("a & b <c>.csv", report, ["Sales reached ₹5,000"], report.of("risk"), report.actions)
    text = "".join(page.extract_text() for page in PdfReader(io.BytesIO(data)).pages)
    assert "₹5,000" in text and "a & b <c>.csv" in text and "What to do next" in text


def test_gemini_gets_a_summary_and_never_the_rows():
    seen = {}

    def generate_content(**request):
        seen.update(request)
        return SimpleNamespace(text='{"trends": ["t"], "risks": [], "actions": ["a"]}')

    report = analysis.analyse(frame("name,sales\nAsha Verma,10\nRavi Kumar,20\nMeena Shah,30\n"))
    result = ai.explain(report, SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
    assert result.trends == ["t"]
    assert "Asha" not in seen["contents"]


def test_app_shows_findings_without_a_key(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=40).run()
    app.toggle[0].set_value(True).run()
    assert not app.exception
    assert app.metric[0].value == f"{len(analysis.read_csv(SAMPLE)):,}"
    assert [s.value for s in app.subheader][:3] == ["What is happening", "Risks", "What to do next"]
