"""XLSXPort clean-room workbook bridge (ADR-0094).

Ministries and facilities hand the estate Excel workbooks, not just
CSV. XLSX is a ZIP of XML — the stdlib (zipfile + xml.etree) is the
whole reader, and csvpath's sha256-pinned rulesets are the whole
validator. There is exactly one adapter, stdlib-cleanroom, and it is
not a degraded fallback of anything.

Doctrines honoured:
- ADR-0005: stdlib-only packages. openpyxl (MIT) is refused — not for
  licence, for dependency purity: a wheel would demand another
  amendment; the ZIP+XML stdlib needs none (REFUSED_DEPENDENCY pins
  this as data).
- The sheet is declared, never guessed: a multi-sheet workbook refuses
  without a declared sheet and names the candidates; a single-sheet
  workbook states its sheet implicitly.
- Formulas are never evaluated: a validator is not a spreadsheet
  engine. A formula cell's CACHED value is used and stated; a formula
  cell with no cached value is absence — and absence is not a value.
- Legacy formats refuse with the doctrine named: .xls (OLE2 binary)
  and .xlsb are operator-converts-upstream, never sniffed.
- The checksum is the contract: rows are serialized deterministically
  and validated through csvpath's pinned rulesets (ADR-0092/0093);
  any ruleset edit moves the pin and fails loudly.
- Date coercion refused: Excel serial dates are numbers; they are
  passed through as-is and fail ISO date rules NAMED, never silently
  converted.
"""

import csv
import io
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "csvpath"))
import csvpath  # noqa: E402

__version__ = "1.0.0"

# ---------------------------------------------------------------------------
# Adapter declaration. Like csvpath there is no wheel and no external
# runtime: openpyxl is refused for dependency purity (ADR-0005), and this
# stdlib re-implementation is the ONLY adapter.
# ---------------------------------------------------------------------------

ADAPTER = "stdlib-cleanroom"
REFUSED_DEPENDENCY = ("openpyxl (MIT) — refused: not for licence, for "
                      "dependency purity (ADR-0005); XLSX is a ZIP of "
                      "XML and the stdlib is the whole engine")
LEGACY_FORMATS = (".xls (OLE2 binary) and .xlsb — refused: the operator "
                  "converts upstream; the format is never sniffed")

# Formulas are never evaluated — pinned as data, not implied by code.
EVALUATES_FORMULAS = False

MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = ("http://schemas.openxmlformats.org/officeDocument/2006/"
          "relationships")
PKG_REL_NS = ("http://schemas.openxmlformats.org/package/2006/"
              "relationships")
NS = {"m": MAIN_NS}
R_ID = "{%s}id" % REL_NS

OLE2_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


class XlsxError(Exception):
    """Generic bridge failure."""


class XlsxRefusal(XlsxError):
    """Stated refusal — always names its reason."""


def _open(data):
    """Open workbook bytes fail-closed. Legacy OLE2 and non-ZIP bytes
    refuse with the doctrine named; corrupt ZIPs refuse, never crash."""
    if isinstance(data, str):
        raise XlsxRefusal(
            "xlsxport reads workbook BYTES — text goes to csvpath "
            "directly; the format is declared, never sniffed")
    if data.startswith(OLE2_MAGIC):
        raise XlsxRefusal(
            "legacy .xls OLE2 signature detected — refused: %s"
            % LEGACY_FORMATS)
    if not data.startswith(b"PK"):
        raise XlsxRefusal(
            "no ZIP signature — refused: this is not an xlsx workbook "
            "and the format is never sniffed")
    try:
        return zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise XlsxRefusal(
            "corrupt ZIP container — refused fail-closed: %s" % exc)


def _col_index(ref):
    """Cell reference ('BC14') -> zero-based column index."""
    letters = re.match(r"([A-Za-z]+)", ref).group(1).upper()
    idx = 0
    for ch in letters:
        idx = idx * 26 + ord(ch) - 64
    return idx - 1


def _text_of(element):
    return "".join(t.text or "" for t in element.iter()
                   if t.tag.endswith("}t"))


def _shared_strings(zf):
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    return [_text_of(si) for si in root.findall("m:si", NS)]


def sheets(zf):
    """Workbook sheet names and part paths, in workbook order. The sheet
    inventory is read, never guessed."""
    workbook = ET.fromstring(zf.read("xl/workbook.xml"))
    rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    targets = {rel.get("Id"): rel.get("Target")
               for rel in rels.findall("{%s}Relationship" % PKG_REL_NS)}
    out = []
    sheets_el = workbook.find("m:sheets", NS)
    if sheets_el is None:
        raise XlsxRefusal("workbook.xml carries no sheets element — "
                          "refused fail-closed")
    for sh in sheets_el.findall("m:sheet", NS):
        target = targets.get(sh.get(R_ID))
        if target is None:
            raise XlsxRefusal("sheet %r has no relationship target — "
                              "refused fail-closed" % sh.get("name"))
        path = ("xl/" + target) if not target.startswith("/") \
            else target.lstrip("/")
        out.append({"name": sh.get("name"), "path": path})
    return out


def read_sheet(zf, path, shared):
    """One worksheet -> (rows, formula_count). Cells resolve by type:
    shared strings, inline strings, and everything else as the raw
    cached value text. Formula cells count themselves; their cached
    value is what gets read — evaluation is refused by name."""
    root = ET.fromstring(zf.read(path))
    sheet_data = root.find("m:sheetData", NS)
    if sheet_data is None:
        raise XlsxRefusal("sheet part %r carries no sheetData — refused "
                          "fail-closed" % path)
    rows = []
    formulas = 0
    for row in sheet_data.findall("m:row", NS):
        cells = {}
        width = 0
        for c in row.findall("m:c", NS):
            idx = _col_index(c.get("r", "A1"))
            width = max(width, idx + 1)
            if c.find("m:f", NS) is not None:
                formulas += 1
            ctype = c.get("t")
            v = c.find("m:v", NS)
            if ctype == "s":
                text = (shared[int(v.text)]
                        if v is not None and v.text is not None else "")
            elif ctype == "inlineStr":
                is_el = c.find("m:is", NS)
                text = _text_of(is_el) if is_el is not None else ""
            else:
                text = v.text if v is not None and v.text is not None \
                    else ""
            cells[idx] = text
        rows.append([cells.get(i, "") for i in range(width)]
                    if width else [])
    return rows, formulas


def read_workbook(data):
    """Workbook bytes -> {sheets, rows, formula_cells}. Deterministic:
    same bytes, same rows, same order — the checksum is the contract."""
    zf = _open(data)
    shared = _shared_strings(zf)
    sheet_list = sheets(zf)
    out = {"sheets": [], "rows": {}, "formula_cells": 0}
    for sheet in sheet_list:
        rows, formulas = read_sheet(zf, sheet["path"], shared)
        out["sheets"].append(sheet["name"])
        out["rows"][sheet["name"]] = rows
        out["formula_cells"] += formulas
    return out


def _rows_to_csv(rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    for row in rows:
        writer.writerow(row)
    return buf.getvalue()


def validate(data, ruleset_name, sheet=None):
    """Workbook bytes -> declared sheet -> CSV text -> csvpath.validate.

    The sheet is declared, never guessed. The report is csvpath's report
    extended with the workbook source: format, adapter, resolved sheet,
    the sheet inventory, and the stated formula posture.
    """
    workbook = read_workbook(data)
    names = workbook["sheets"]
    if not names:
        raise XlsxRefusal("workbook declares zero sheets — refused "
                          "fail-closed")
    explicit = sheet is not None
    if not explicit:
        if len(names) > 1:
            raise XlsxRefusal(
                "multi-sheet workbook (%s) — refused: the sheet is "
                "declared, never guessed" % ", ".join(names))
        resolved = names[0]
    elif sheet not in names:
        raise XlsxRefusal(
            "declared sheet %r absent — the workbook carries: %s"
            % (sheet, ", ".join(names)))
    else:
        resolved = sheet
    report = csvpath.validate(_rows_to_csv(workbook["rows"][resolved]),
                              ruleset_name)
    report["source"] = {
        "format": "xlsx",
        "adapter": ADAPTER,
        "sheet": resolved,
        "sheets": names,
        "sheet_selection": ("declared" if explicit
                            else "implicit (single-sheet workbook, "
                                 "stated)"),
        "formula_cells": workbook["formula_cells"],
        "formulas_evaluated": EVALUATES_FORMULAS,
        "formulas_stated": ("cached values used; evaluation refused by "
                            "name — a validator is not a spreadsheet "
                            "engine"),
    }
    return report


def census():
    """Everything the demo pins is computed here."""
    return {
        "adapter": ADAPTER,
        "version": __version__,
        "refused_dependency": REFUSED_DEPENDENCY,
        "legacy_refused": LEGACY_FORMATS,
        "evaluates_formulas": EVALUATES_FORMULAS,
    }


__all__ = [
    "ADAPTER", "REFUSED_DEPENDENCY", "LEGACY_FORMATS", "EVALUATES_FORMULAS",
    "XlsxError", "XlsxRefusal",
    "sheets", "read_sheet", "read_workbook", "validate", "census",
]
