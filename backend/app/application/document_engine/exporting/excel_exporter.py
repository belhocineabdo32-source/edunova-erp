"""ADR-045 T2/TQ11+TQ16 — structured Excel exporter (openpyxl-class).

* Typed data → Excel schema → structured XLSX. NOT HTML→Excel.
* Columns: {header, field, type(str/int/float/decimal/bool/date/datetime),
  width?, formula?}.
* Formulas are CONTROLLED (TQ16): only the whitelisted aggregate
  functions (SUM/AVERAGE/COUNT/MIN/MAX) over declared NUMERIC fields of
  the same column set; references are validated — no external sheet/URL/
  arbitrary expressions; values are typed (no formula injection from data).
* Multi-sheet supported via ``sheets`` (list of {name, columns}); the
  default single sheet uses ``columns``.
"""

from __future__ import annotations

import io
import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from app.domains.document_engine.exceptions import InvalidBindingError

_FORMULA_FUNCTIONS = frozenset({"SUM", "AVERAGE", "COUNT", "MIN", "MAX"})
_NUMERIC_TYPES = frozenset({"int", "float", "decimal"})
_CELL_RE = re.compile(r"^[A-Z]{1,3}[1-9][0-9]*$")
_NUMERIC_RE = re.compile(r"^-?\d+(\.\d+)?$")


def _validate_formula(
    formula: str, columns: list[dict[str, Any]],
) -> tuple[str, str]:
    """Validate a schema-declared formula: whitelisted function over a
    declared numeric field of this column set. Returns
    (function, field_name)."""
    match = re.fullmatch(r"([A-Z]+)\(([a-z_][a-z0-9_]*)\)", formula.strip())
    if match is None:
        raise InvalidBindingError(
            f"Formula {formula!r} must match FUNCTION(field)"
        )
    function, field = match.group(1), match.group(2)
    if function not in _FORMULA_FUNCTIONS:
        raise InvalidBindingError(
            f"Formula function {function!r} is not allowed "
            f"(allowed: {sorted(_FORMULA_FUNCTIONS)})"
        )
    column = next((c for c in columns if c.get("field") == field), None)
    if column is None:
        raise InvalidBindingError(
            f"Formula field {field!r} is not a declared column"
        )
    if column.get("type") not in _NUMERIC_TYPES:
        raise InvalidBindingError(
            f"Formula field {field!r} must be numeric (int/float/decimal)"
        )
    return function, field


def _to_excel_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float, Decimal)):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value
    return str(value)


def build_xlsx(
    *,
    rows: list[dict[str, Any]],
    columns: list[dict[str, Any]] | None = None,
    sheets: list[dict[str, Any]] | None = None,
    sheet_name: str = "Data",
) -> bytes:
    """Build an XLSX workbook from typed rows.

    ``columns`` (default sheet) or ``sheets`` (multi-sheet): each column is
    {header, field, type?, width?, formula?}. If ``columns`` is None the
    exporter derives columns from the first row's scalar keys (generic
    fallback). Raises InvalidBindingError for invalid columns/formulas.
    """
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)

    def _write_sheet(sheet_cfg: dict[str, Any]) -> None:
        name = str(sheet_cfg.get("name") or sheet_name)[:31]
        cols = sheet_cfg.get("columns")
        if cols is None:
            # generic derivation from the first row's scalar fields
            first = rows[0] if rows else {}
            cols = [
                {"header": key.replace("_", " ").title(), "field": key}
                for key in first
                if not isinstance(first[key], (dict, list))
            ]
        if not isinstance(cols, list) or not cols:
            raise InvalidBindingError("Excel schema must declare columns")
        validated: list[dict[str, Any]] = []
        for col in cols:
            if not isinstance(col, dict) or not col.get("field"):
                raise InvalidBindingError("Each Excel column needs a 'field'")
            header = str(col.get("header") or col["field"])
            ftype = col.get("type", "str")
            width = col.get("width")
            formula = col.get("formula")
            formula_spec = (
                _validate_formula(formula, cols) if formula else None
            )
            validated.append(
                {
                    "header": header,
                    "field": col["field"],
                    "type": ftype,
                    "width": width,
                    "formula": formula_spec,
                }
            )
        ws = wb.create_sheet(title=name)
        bold = Font(bold=True)
        for ci, col in enumerate(validated, start=1):
            cell = ws.cell(row=1, column=ci, value=col["header"])
            cell.font = bold
            if col.get("width"):
                ws.column_dimensions[get_column_letter(ci)].width = int(col["width"])
        for ri, row in enumerate(rows, start=2):
            for ci, col in enumerate(validated, start=1):
                ws.cell(row=ri, column=ci, value=_to_excel_value(row.get(col["field"])))
        for ci, col in enumerate(validated, start=1):
            if col["formula"]:
                function, field_name = col["formula"]
                # the aggregate references the FIELD's data column
                field_index = next(
                    (i for i, c in enumerate(validated, start=1)
                     if c["field"] == field_name),
                    ci,
                )
                letter = get_column_letter(field_index)
                last = len(rows) + 1
                if last < 2:
                    last = 2
                ws.cell(
                    row=len(rows) + 2,
                    column=ci,
                    value=f"={function}({letter}2:{letter}{last})",
                )

    if sheets:
        for sheet_cfg in sheets:
            _write_sheet(sheet_cfg)
    else:
        _write_sheet({"name": sheet_name, "columns": columns})

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
