"""DOCXPort clean-room document bridge (ADR-0095).

Ministries and facilities hand the estate Word documents with tables,
not just CSV and workbooks. DOCX is a ZIP of XML — the stdlib (zipfile
+ xml.etree) is the whole reader, and csvpath's sha256-pinned rulesets
are the whole validator. There is exactly one adapter,
stdlib-cleanroom, and it is not a degraded fallback of anything.

Doctrines honoured:
- ADR-0005: stdlib-only packages. python-docx (MIT) is refused — not
  for licence, for dependency purity: a wheel would demand another
  amendment; the ZIP+XML stdlib needs none (REFUSED_DEPENDENCY pins
  this as data).
- The table is declared, never guessed: a multi-table document refuses
  without a declared table and names the candidates; a single-table
  document states its table implicitly.
- Prose is never data: paragraphs outside tables are counted and
  stated, never silently coerced into rows. Only w:tbl rows become
  rows (EXTRACTS_PARAGRAPHS pins this as data).
- Merges and nesting refuse fail-closed: gridSpan/vMerge cells and
  nested tables are layout, not data — the operator unmerges upstream,
  the bridge never flattens silently (FLATTENS_MERGES pins this).
- Legacy formats refuse with the doctrine named: .doc (OLE2 binary)
  and .rtf are operator-converts-upstream, never sniffed.
- The checksum is the contract: rows are serialized deterministically
  and validated through csvpath's pinned rulesets (ADR-0092/0093);
  any ruleset edit moves the pin and fails loudly.
"""

import csv
import io
import os
import sys
import zipfile
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "csvpath"))
import csvpath  # noqa: E402

__version__ = "1.0.0"

# ---------------------------------------------------------------------------
# Adapter declaration. Like csvpath and xlsxport there is no wheel and no
# external runtime: python-docx is refused for dependency purity (ADR-0005),
# and this stdlib re-implementation is the ONLY adapter.
# ---------------------------------------------------------------------------

ADAPTER = "stdlib-cleanroom"
REFUSED_DEPENDENCY = ("python-docx (MIT) — refused: not for licence, for "
                      "dependency purity (ADR-0005); DOCX is a ZIP of "
                      "XML and the stdlib is the whole engine")
LEGACY_FORMATS = (".doc (OLE2 binary) and .rtf — refused: the operator "
                  "converts upstream; the format is never sniffed")

# Prose is never data — pinned as data, not implied by code.
EXTRACTS_PARAGRAPHS = False
# Merged/nested cells are never flattened — pinned as data.
FLATTENS_MERGES = False

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _w(tag):
    return "{%s}%s" % (W_NS, tag)


OLE2_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


class DocxError(Exception):
    """Generic bridge failure."""


class DocxRefusal(DocxError):
    """Stated refusal — always names its reason."""


def _open(data):
    """Open document bytes fail-closed. Legacy OLE2 and non-ZIP bytes
    refuse with the doctrine named; corrupt ZIPs refuse, never crash.
    A ZIP without word/document.xml is not a Word document — refused."""
    if isinstance(data, str):
        raise DocxRefusal(
            "docxport reads document BYTES — text goes to csvpath "
            "directly; the format is declared, never sniffed")
    if data.startswith(OLE2_MAGIC):
        raise DocxRefusal(
            "legacy .doc OLE2 signature detected — refused: %s"
            % LEGACY_FORMATS)
    if not data.startswith(b"PK"):
        raise DocxRefusal(
            "no ZIP signature — refused: this is not a docx document "
            "and the format is never sniffed")
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise DocxRefusal(
            "corrupt ZIP container — refused fail-closed: %s" % exc)
    if "word/document.xml" not in zf.namelist():
        raise DocxRefusal(
            "no word/document.xml part — refused: this ZIP is not a "
            "Word document; the format is declared, never sniffed")
    return zf


def _paragraph_text(paragraph):
    return "".join(t.text or "" for t in paragraph.iter(_w("t")))


def _cell_text(cell):
    """One w:tc -> its text. Paragraphs within a cell join with a single
    space — stated, deterministic. Merged and nested content refuses
    before this is ever asked to flatten it."""
    parts = [_paragraph_text(p).strip()
             for p in cell.findall(_w("p"))]
    return " ".join(part for part in parts if part)


def _read_tables(root):
    """Body-level tables -> rows, with merges and nesting refused
    fail-closed naming row and kind. Returns (tables, prose_count):
    prose paragraphs outside tables are counted, never read as data."""
    body = root.find(_w("body"))
    if body is None:
        raise DocxRefusal("document.xml carries no body — refused "
                          "fail-closed")
    tables = []
    prose = 0
    for child in body:
        if child.tag == _w("p"):
            prose += 1
        elif child.tag == _w("tbl"):
            rows = []
            for r, tr in enumerate(child.findall(_w("tr")), start=1):
                row = []
                for tc in tr.findall(_w("tc")):
                    tc_pr = tc.find(_w("tcPr"))
                    if tc_pr is not None:
                        if tc_pr.find(_w("gridSpan")) is not None:
                            raise DocxRefusal(
                                "gridSpan merge at table %d row %d — "
                                "refused: merges are layout, not data; "
                                "the operator unmerges upstream"
                                % (len(tables), r))
                        if tc_pr.find(_w("vMerge")) is not None:
                            raise DocxRefusal(
                                "vMerge merge at table %d row %d — "
                                "refused: merges are layout, not data; "
                                "the operator unmerges upstream"
                                % (len(tables), r))
                    if tc.find(_w("tbl")) is not None:
                        raise DocxRefusal(
                            "nested table at table %d row %d — refused: "
                            "nesting is layout, not data; the operator "
                            "flattens upstream" % (len(tables), r))
                    row.append(_cell_text(tc))
                rows.append(row)
            tables.append(rows)
    return tables, prose


def read_document(data):
    """Document bytes -> {tables, prose_paragraphs}. Deterministic: same
    bytes, same rows, same order — the checksum is the contract. Prose
    paragraphs are counted and stated, never read as data."""
    zf = _open(data)
    root = ET.fromstring(zf.read("word/document.xml"))
    tables, prose = _read_tables(root)
    return {"tables": tables, "prose_paragraphs": prose}


def _rows_to_csv(rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    for row in rows:
        writer.writerow(row)
    return buf.getvalue()


def _inventory(tables):
    return [{"index": i,
             "rows": len(rows),
             "cols": max((len(r) for r in rows), default=0)}
            for i, rows in enumerate(tables)]


def _candidates(inventory):
    return ", ".join("table %d (%d rows x %d cols)"
                     % (e["index"], e["rows"], e["cols"])
                     for e in inventory)


def validate(data, ruleset_name, table=None):
    """Document bytes -> declared table -> CSV text -> csvpath.validate.

    The table is declared, never guessed. The report is csvpath's report
    extended with the document source: format, adapter, resolved table,
    the table inventory, and the stated prose/merge posture.
    """
    document = read_document(data)
    tables = document["tables"]
    inventory = _inventory(tables)
    if not tables:
        raise DocxRefusal(
            "document carries zero tables (%d prose paragraphs stated) "
            "— refused: prose is never data; only w:tbl rows become "
            "rows" % document["prose_paragraphs"])
    explicit = table is not None
    if not explicit:
        if len(tables) > 1:
            raise DocxRefusal(
                "multi-table document (%s) — refused: the table is "
                "declared, never guessed" % _candidates(inventory))
        resolved = 0
    elif not isinstance(table, int) or isinstance(table, bool):
        raise DocxRefusal(
            "declared table %r is not an integer index — the table is "
            "declared, never guessed" % (table,))
    elif table < 0 or table >= len(tables):
        raise DocxRefusal(
            "declared table %d absent — the document carries: %s"
            % (table, _candidates(inventory)))
    else:
        resolved = table
    report = csvpath.validate(_rows_to_csv(tables[resolved]),
                              ruleset_name)
    report["source"] = {
        "format": "docx",
        "adapter": ADAPTER,
        "table": resolved,
        "tables": inventory,
        "table_selection": ("declared" if explicit
                            else "implicit (single-table document, "
                                 "stated)"),
        "prose_paragraphs": document["prose_paragraphs"],
        "paragraphs_extracted": EXTRACTS_PARAGRAPHS,
        "paragraphs_stated": ("prose is never data; only w:tbl rows "
                              "become rows — a validator is not a "
                              "document renderer"),
        "merges_flattened": FLATTENS_MERGES,
        "merges_stated": ("merged and nested cells refuse fail-closed — "
                          "layout is not data; the operator unmerges "
                          "upstream"),
    }
    return report


def census():
    """Everything the demo pins is computed here."""
    return {
        "adapter": ADAPTER,
        "version": __version__,
        "refused_dependency": REFUSED_DEPENDENCY,
        "legacy_refused": LEGACY_FORMATS,
        "extracts_paragraphs": EXTRACTS_PARAGRAPHS,
        "flattens_merges": FLATTENS_MERGES,
    }


__all__ = [
    "ADAPTER", "REFUSED_DEPENDENCY", "LEGACY_FORMATS",
    "EXTRACTS_PARAGRAPHS", "FLATTENS_MERGES",
    "DocxError", "DocxRefusal",
    "read_document", "validate", "census",
]
