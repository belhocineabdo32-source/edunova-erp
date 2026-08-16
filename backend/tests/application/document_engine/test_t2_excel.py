"""ADR-045 T2 — structured Excel exporter tests (TQ11/TQ16): real XLSX
workbooks, headers/rows/types/dates, multi-sheet, CONTROLLED formulas,
and rejection of arbitrary formulas."""

from __future__ import annotations

import io
from datetime import date, datetime

import pytest

from app.application.document_engine.exporting import build_xlsx
from app.domains.document_engine.exceptions import InvalidBindingError

COLUMNS = [
    {"header": "Name", "field": "name", "type": "str"},
    {"header": "Amount", "field": "amount", "type": "decimal"},
    {"header": "Paid On", "field": "paid_at", "type": "date"},
    {"header": "Total", "field": "total", "type": "decimal", "formula": "SUM(amount)"},
]

ROWS = [
    {"name": "Ann", "amount": 100.5, "paid_at": date(2026, 9, 1)},
    {"name": "Bob", "amount": 200.0, "paid_at": date(2026, 9, 2)},
]


def _open_xlsx(content: bytes):
    from openpyxl import load_workbook

    return load_workbook(io.BytesIO(content))


class TestStructuredExcel:
    def test_workbook_headers_rows_types(self) -> None:
        content = build_xlsx(rows=ROWS, columns=COLUMNS)
        assert content[:2] == b"PK"  # zip container
        wb = _open_xlsx(content)
        ws = wb["Data"]
        assert [c.value for c in ws[1]] == ["Name", "Amount", "Paid On", "Total"]
        assert ws["A2"].value == "Ann"
        assert ws["B2"].value == 100.5
        # openpyxl round-trips date cells as datetime (Excel date semantics)
        assert ws["C2"].value == datetime(2026, 9, 1, 0, 0)
        assert ws.max_row == 4  # header + 2 rows + formula row

    def test_controlled_formula_written(self) -> None:
        content = build_xlsx(rows=ROWS, columns=COLUMNS)
        wb = _open_xlsx(content)
        ws = wb["Data"]
        assert ws["D4"].value == "=SUM(B2:B3)"

    def test_multi_sheet(self) -> None:
        content = build_xlsx(
            rows=ROWS,
            sheets=[
                {"name": "Summary", "columns": COLUMNS},
                {"name": "Detail", "columns": [{"header": "Name", "field": "name"}]},
            ],
        )
        wb = _open_xlsx(content)
        assert wb.sheetnames == ["Summary", "Detail"]

    def test_generic_fallback_columns(self) -> None:
        content = build_xlsx(rows=[{"a": 1, "b": "x"}])
        wb = _open_xlsx(content)
        ws = wb.active
        assert ws["A1"].value == "A"
        assert ws["B1"].value == "B"

    def test_datetime_and_number_handling(self) -> None:
        rows = [{"dt": datetime(2026, 9, 1, 10, 30), "n": 7}]
        content = build_xlsx(
            rows=rows,
            columns=[
                {"header": "When", "field": "dt", "type": "datetime"},
                {"header": "N", "field": "n", "type": "int"},
            ],
        )
        wb = _open_xlsx(content)
        ws = wb.active
        assert ws["A2"].value == datetime(2026, 9, 1, 10, 30)
        assert ws["B2"].value == 7

    def test_widths_applied(self) -> None:
        content = build_xlsx(
            rows=ROWS,
            columns=[{"header": "Name", "field": "name", "width": 40}],
        )
        wb = _open_xlsx(content)
        assert wb.active.column_dimensions["A"].width == 40


class TestControlledFormulas:
    def test_rejects_unknown_function(self) -> None:
        with pytest.raises(InvalidBindingError):
            build_xlsx(
                rows=ROWS,
                columns=[
                    {"header": "A", "field": "amount", "type": "decimal"},
                    {"header": "X", "field": "evil", "type": "decimal", "formula": "HYPERLINK(a)"},
                ],
            )

    def test_rejects_formula_on_unknown_field(self) -> None:
        with pytest.raises(InvalidBindingError):
            build_xlsx(
                rows=ROWS,
                columns=[
                    {"header": "A", "field": "amount", "type": "decimal"},
                    {"header": "X", "field": "x", "type": "decimal", "formula": "SUM(nope)"},
                ],
            )

    def test_rejects_formula_on_non_numeric_field(self) -> None:
        with pytest.raises(InvalidBindingError):
            build_xlsx(
                rows=ROWS,
                columns=[
                    {"header": "A", "field": "name", "type": "str"},
                    {"header": "X", "field": "x", "type": "str", "formula": "SUM(name)"},
                ],
            )

    def test_rejects_malformed_formula(self) -> None:
        with pytest.raises(InvalidBindingError):
            build_xlsx(
                rows=ROWS,
                columns=[
                    {"header": "A", "field": "amount", "type": "decimal"},
                    {"header": "X", "field": "x", "type": "decimal", "formula": "SUM(B2:B3)+1"},
                ],
            )

    def test_no_formula_injection_from_data(self) -> None:
        """Cell values from data are never interpreted as formulas."""
        content = build_xlsx(
            rows=[{"name": "=1+1"}],
            columns=[{"header": "Name", "field": "name", "type": "str"}],
        )
        wb = _open_xlsx(content)
        assert wb.active["A2"].value == "=1+1"
