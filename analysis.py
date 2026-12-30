"""Turns any business CSV into numbers, findings and actions. No network and no AI."""

from __future__ import annotations

import io
import re
import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

ID_NAME = re.compile(r"(^|[\s_])(id|no|number|phone|mobile|pin|pincode|zip|code|year)$", re.IGNORECASE)
RATE_NAME = re.compile(r"price|rate|ratio|percent|pct|%|age|rating|score|margin|avg|average", re.IGNORECASE)
MEASURE_NAMES = ("revenue", "sales", "amount", "total", "turnover", "income", "gmv", "profit", "value")
MAX_BYTES = 50 * 1024 * 1024


@dataclass
class Finding:
    """kind is 'trend' or 'risk'. action is what the founder can do about it."""

    kind: str
    text: str
    action: str


@dataclass
class Report:
    rows: int
    columns: int
    missing: int
    duplicates: int
    measures: list[str]
    main: str | None
    date: str | None
    categories: list[str]
    monthly: pd.Series | None = None
    breakdown: pd.Series | None = None
    findings: list[Finding] = field(default_factory=list)

    def of(self, kind: str) -> list[str]:
        return [f.text for f in self.findings if f.kind == kind]

    @property
    def actions(self) -> list[str]:
        return list(dict.fromkeys(f.action for f in self.findings))


def read_csv(data: bytes) -> pd.DataFrame:
    """Reads a CSV with any common separator and encoding, and repairs numbers and dates stored as text."""
    if len(data) > MAX_BYTES:
        raise ValueError("The file is larger than 50 MB.")
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            text = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError("The text encoding is not supported. Save the file as CSV UTF-8.")
    first = text.split("\n", 1)[0]
    separator = max(",;\t|", key=first.count)
    try:
        df = pd.read_csv(io.StringIO(text), sep=separator, dtype=str)  # text first, so 007 and +91... survive
    except Exception as error:
        raise ValueError(f"The file could not be read as a CSV: {error}") from error
    df = df.dropna(how="all").dropna(axis=1, how="all")
    df.columns = [str(c).strip() for c in df.columns]
    if df.empty:
        raise ValueError("The file has no data rows.")
    return df.apply(_repair)


def _repair(column: pd.Series) -> pd.Series:
    text = column.dropna().astype(str).str.strip()
    if text.empty:
        return column

    # "₹1,20,000", "$45.50", "(300)" and "12%" are numbers. A phone number or "007" stays text.
    plain = text.str.replace(r"^\((.*)\)$", r"-\1", regex=True).str.replace(r"[₹$€£,%\s]|^Rs\.?|^INR", "", regex=True)
    numbers = pd.to_numeric(plain, errors="coerce")
    if numbers.notna().mean() >= 0.9 and not text.str.match(r"^0\d|^\+").any():
        return numbers.reindex(column.index)

    if text.str.contains(r"\d{1,4}[-/. ]\w{1,9}[-/. ]\d{2,4}").mean() >= 0.9:
        # Day first, as in India, unless a value such as 03/25/2026 shows the month is first
        parts = text.str.extract(r"^(\d{1,2})[-/.](\d{1,2})[-/.]\d{2,4}").astype(float)
        month_first = bool((parts[1] > 12).any() and not (parts[0] > 12).any())
        iso = text.str.match(r"^\d{4}-").all()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dates = pd.to_datetime(text, errors="coerce", format="mixed", dayfirst=not month_first and not iso)
        if dates.notna().mean() >= 0.9:
            return dates.reindex(column.index)
    return column


def number(value: float) -> str:
    return f"{value:,.0f}" if abs(value) >= 100 or float(value).is_integer() else f"{value:,.2f}"


def analyse(df: pd.DataFrame) -> Report:
    measures = [c for c in df.select_dtypes("number") if not ID_NAME.search(c) and df[c].nunique() > 1]
    named = [c for word in MEASURE_NAMES for c in measures if word in c.lower()]
    totals = [c for c in measures if not RATE_NAME.search(c)]
    main = next(iter(named or totals or measures), None)
    dates = [c for c in df if pd.api.types.is_datetime64_any_dtype(df[c])]
    text = df.select_dtypes(exclude=["number", "datetime"])
    categories = [c for c in text if 2 <= df[c].nunique() <= max(20, len(df) // 20) and df[c].nunique() < len(df)]

    report = Report(
        rows=len(df), columns=df.shape[1], missing=int(df.isna().sum().sum()), duplicates=int(df.duplicated().sum()),
        measures=measures, main=main, date=dates[0] if dates else None, categories=categories,
    )
    if main:
        _over_time(df, report)
        _by_category(df, report)
        _relations(df, report)
        _outliers(df, report)
    _quality(df, report)
    return report


def _is_rate(name: str) -> bool:
    return bool(RATE_NAME.search(name)) and not any(w in name.lower() for w in MEASURE_NAMES)


def _over_time(df: pd.DataFrame, report: Report) -> None:
    if not report.date:
        return
    main = report.main
    by_month = df.dropna(subset=[report.date]).set_index(report.date)[main].resample("MS")
    monthly = by_month.mean() if _is_rate(main) else by_month.sum()
    if len(monthly) < 2:
        return
    report.monthly = monthly
    last_day = df[report.date].max()
    if not _is_rate(main) and last_day.day < last_day.days_in_month - 3 and len(monthly) > 2:
        monthly = monthly[:-1]  # a month that is not over yet would look like a fall
    now, before = monthly.iloc[-1], monthly.iloc[-2]
    if before > 0:
        change = (now / before - 1) * 100
        when = f"{monthly.index[-1]:%b %Y}"
        text = f"{main} was {number(now)} in {when}, {abs(change):.0f}% {'up' if change >= 0 else 'down'} on the month before."
        if change <= -10:
            report.findings.append(Finding("risk", text, f"Find out what changed in {when}: compare its products, customers and prices with the month before."))
        else:
            report.findings.append(Finding("trend", text, f"Keep doing what worked in {when} and check that stock and staff can follow."))
    if len(monthly) >= 4:
        best = monthly.idxmax()
        report.findings.append(Finding("trend", f"The best month was {best:%b %Y} with {main} of {number(monthly.max())}.",
                                       f"Look at what was different in {best:%b %Y} and plan it again."))


def _by_category(df: pd.DataFrame, report: Report) -> None:
    main = report.main
    if _is_rate(main) or (df[main] < 0).any():
        return
    for position, column in enumerate(report.categories[:3]):
        totals = df.groupby(column)[main].sum().sort_values(ascending=False)
        if totals.sum() <= 0:
            continue
        if position == 0:
            report.breakdown = totals
        share = totals.iloc[0] / totals.sum() * 100
        text = f"{totals.index[0]} brings {share:.0f}% of {main} (by {column})."
        if share >= 50 and len(totals) > 2:
            report.findings.append(Finding("risk", text + " The business leans on one source.",
                                           f"Set a target for the next two in {column}: {', '.join(map(str, totals.index[1:3]))}."))
        elif share >= 1.5 * 100 / len(totals):
            report.findings.append(Finding("trend", text, f"Give {totals.index[0]} first place in stock and marketing."))
        if len(totals) >= 5 and totals.iloc[-1] / totals.sum() < 0.03:
            report.findings.append(Finding("trend", f"{totals.index[-1]} brings only {totals.iloc[-1] / totals.sum() * 100:.1f}% of {main}.",
                                           f"Decide whether {totals.index[-1]} is worth its cost."))


def _relations(df: pd.DataFrame, report: Report) -> None:
    if len(df) < 20:
        return
    others = [c for c in report.measures if c != report.main]
    links = df[others].corrwith(df[report.main], method="spearman").dropna()
    links = links[links.abs() >= 0.5]
    if not links.empty:
        name = links.abs().idxmax()
        direction = "higher" if links[name] > 0 else "lower"
        report.findings.append(Finding("trend", f"When {name} is high, {report.main} is usually {direction}.",
                                       f"Test a small change in {name} and watch {report.main} before you change it everywhere."))


def _outliers(df: pd.DataFrame, report: Report) -> None:
    values = df[report.main].dropna()
    low, high = np.percentile(values, [25, 75]) if len(values) >= 20 else (0, 0)
    if high > low:
        unusual = values[(values > high + 3 * (high - low)) | (values < low - 3 * (high - low))]
        if len(unusual):
            report.findings.append(Finding("risk", f"{len(unusual)} rows have a very unusual {report.main}, the largest is {number(unusual.loc[unusual.abs().idxmax()])}.",
                                           "Check these rows first: they are either typing mistakes or your most important orders."))
    negative = int((values < 0).sum())
    if negative and "profit" not in report.main.lower():
        report.findings.append(Finding("risk", f"{negative} rows have a negative {report.main}.", "Confirm that these are refunds or returns, and look for a common reason."))


def _quality(df: pd.DataFrame, report: Report) -> None:
    share = df.isna().mean().sort_values(ascending=False)
    if share.iloc[0] >= 0.05:
        report.findings.append(Finding("risk", f"{share.index[0]} is empty in {share.iloc[0] * 100:.0f}% of the rows.",
                                       f"Make {share.index[0]} a required field where the data is entered."))
    if report.duplicates:
        report.findings.append(Finding("risk", f"{report.duplicates} rows are exact copies of another row.",
                                       "Remove the copies before you use the totals: they may be counted twice."))


def compare(old: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    """Totals (or averages, for prices and rates) of the measures that both files have."""
    rows = [("Rows", len(old), len(new))]
    for name in analyse(new).measures:
        if name in old and pd.api.types.is_numeric_dtype(old[name]):
            how = "mean" if _is_rate(name) else "sum"
            rows.append((f"{name} ({'average' if how == 'mean' else 'total'})", old[name].agg(how), new[name].agg(how)))
    table = pd.DataFrame(rows, columns=["Measure", "Earlier file", "This file"])
    table["Change %"] = ((table["This file"] / table["Earlier file"].where(table["Earlier file"] > 0) - 1) * 100).round(1)
    return table
