"""PPTXPort clean-room presentation bridge (ADR-0097).

Ministries and facilities hand the estate slide decks, not just CSV,
workbooks, Word documents, and PDF forms. A PPTX deck is a ZIP of XML:
ppt/presentation.xml plus ppt/slides/slideN.xml in declared authoring
order, with DrawingML a:tbl tables inside. The stdlib zipfile and
ElementTree readers are the whole engine, and csvpath's sha256-pinned
rulesets are the whole validator. There is exactly one adapter,
stdlib-cleanroom, and it is not a degraded fallback of anything.

Doctrines honoured:
- ADR-0005: stdlib-only packages. python-pptx is refused — not for
  licence, for dependency purity: a wheel would demand another
  amendment; the pinned subset needs none (REFUSED_DEPENDENCY pins
  this as data).
- The slide and the table are declared, never guessed: a multi-slide
  deck refuses without a declared slide and names the inventory; a
  multi-table slide refuses without a declared table. Declaration is
  an operator act.
- Prose is never data: shape paragraphs (p:sp/a:p) are counted and
  stated, never coerced into rows — only a:tbl tables become rows
  (EXTRACTS_TEXT_RUNS pins this as data).
- Absence is not a value: an empty cell is named in absent_cells and
  its empty string fails the pinned not_empty rule — absence is stated
  twice, never silently filled.
- Merges are never flattened: gridSpan, rowSpan, hMerge and vMerge
  refuse naming the kind and the cell — layout is not data; the
  operator unmerges upstream (FLATTENS_MERGES pins this as data).
- Refusals name the doctrine: OLE2 .ppt decks are operator-converts-
  upstream; macro-enabled decks are operator-strips-macros-upstream;
  corrupt XML and non-ZIP bytes refuse fail-closed, never sniffed.
- The checksum is the contract: row order follows the declared a:tr
  order, never sorted; rows serialize deterministically into csvpath's
  pinned rulesets (ADR-0092/0093); any ruleset edit moves the pin and
  fails loudly.
"""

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
# Adapter declaration. Like csvpath, xlsxport, docxport and pdfport there
# is no wheel and no external runtime: python-pptx is refused for
# dependency purity (ADR-0005), and this stdlib re-implementation is the
# ONLY adapter.
# ---------------------------------------------------------------------------

ADAPTER = "stdlib-cleanroom"
REFUSED_DEPENDENCY = ("python-pptx (MIT) — refused: not for licence, for "
                      "dependency purity (ADR-0005); a PPTX deck is a ZIP "
                      "of XML and the stdlib zipfile + ElementTree readers "
                      "need no wheel")
LEGACY_FORMATS = ("OLE2 .ppt presentations and macro-enabled decks "
                  "(vbaProject.bin) — refused: the operator converts or "
                  "strips macros upstream; the bridge never silently "
                  "unwraps legacy containers or touches macro code")

# The pinned subset is data, not implied by code.
SUBSET = ("OOXML PPTX: ZIP container, ppt/presentation.xml, "
          "ppt/slides/slideN.xml in declared authoring order, DrawingML "
          "a:tbl tables (a:tr/a:tc) — anything beyond refuses naming the "
          "feature")

# Prose is never data — shape paragraphs are counted and stated, never
# coerced into rows. Pinned as data.
EXTRACTS_TEXT_RUNS = False
# Merged cells are never silently flattened — pinned as data.
FLATTENS_MERGES = False

OLE2_MAGIC = b"\xd0\xcf\x11\xe0"

NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"


def _tag(ns, name):
    return "{%s}%s" % (ns, name)


A_TBL = _tag(NS_A, "tbl")
A_TR = _tag(NS_A, "tr")
A_TC = _tag(NS_A, "tc")
A_P = _tag(NS_A, "p")
A_T = _tag(NS_A, "t")
P_SP = _tag(NS_P, "sp")
P_TXBODY = _tag(NS_P, "txBody")

RE_SLIDE = re.compile(r"^ppt/slides/slide(\d+)\.xml$")


class PptxError(Exception):
    """Generic bridge failure."""


class PptxRefusal(PptxError):
    """Stated refusal — always names its reason."""


def _open_deck(data):
    """Deck bytes -> (ZipFile, slide numbers). OLE2, macros, non-ZIP and
    slide-less decks all refuse with the doctrine named — the format is
    declared, never sniffed."""
    if isinstance(data, str):
        raise PptxRefusal(
            "pptxport reads deck BYTES — text goes to csvpath directly; "
            "the format is declared, never sniffed")
    if data.startswith(OLE2_MAGIC):
        raise PptxRefusal(
            "OLE2 .ppt signature — refused: the operator converts "
            "upstream; %s" % LEGACY_FORMATS)
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise PptxRefusal(
            "no ZIP signature — refused: this is not a PPTX deck and the "
            "format is never sniffed")
    names = zf.namelist()
    if "ppt/vbaProject.bin" in names:
        raise PptxRefusal(
            "macro-enabled deck (ppt/vbaProject.bin) — refused: the "
            "operator strips macros upstream; the bridge never touches "
            "macro code; %s" % LEGACY_FORMATS)
    if "ppt/presentation.xml" not in names:
        raise PptxRefusal(
            "no ppt/presentation.xml — refused: this is not a PPTX deck "
            "and the format is never sniffed")
    slides = sorted(
        int(match.group(1))
        for match in (RE_SLIDE.match(name) for name in names)
        if match is not None)
    if not slides:
        raise PptxRefusal(
            "no ppt/slides/slideN.xml parts — refused: absence is not a "
            "value; a deck without slides is not data")
    return zf, slides


def _cell_text(tc):
    """Cell -> text: all a:t runs concatenated. Deterministic; an empty
    result is absence, named upstream."""
    return "".join(t.text or "" for t in tc.iter(A_T))


_MERGE_ATTRS = ("gridSpan", "rowSpan")
_MERGE_FLAGS = ("hMerge", "vMerge")


def _read_slide(zf, number):
    """slide part -> (tables, prose paragraph count). Merges refuse
    naming the kind and the cell; malformed XML refuses fail-closed.
    Tables keep declared a:tr order, never sorted."""
    part = "ppt/slides/slide%d.xml" % number
    try:
        root = ET.fromstring(zf.read(part))
    except ET.ParseError as exc:
        raise PptxRefusal(
            "malformed XML in slide %d — refused fail-closed: %s"
            % (number, exc))
    tables = []
    for tbl in root.iter(A_TBL):
        rows = []
        for row_index, tr in enumerate(tbl.iter(A_TR), start=1):
            cells = []
            for cell_index, tc in enumerate(tr.iter(A_TC), start=1):
                for attr in _MERGE_ATTRS:
                    value = tc.get(attr)
                    if value is not None and value != "1":
                        raise PptxRefusal(
                            "%s=%s at slide %d row %d cell %d — refused: "
                            "layout is not data; merges are never "
                            "flattened (FLATTENS_MERGES=False); the "
                            "operator unmerges upstream"
                            % (attr, value, number, row_index, cell_index))
                for attr in _MERGE_FLAGS:
                    if tc.get(attr) in ("true", "1"):
                        raise PptxRefusal(
                            "%s merge at slide %d row %d cell %d — "
                            "refused: layout is not data; merges are "
                            "never flattened (FLATTENS_MERGES=False); "
                            "the operator unmerges upstream"
                            % (attr, number, row_index, cell_index))
                cells.append(_cell_text(tc))
            rows.append(cells)
        tables.append(rows)
    prose = 0
    for sp in root.iter(P_SP):
        txbody = sp.find(P_TXBODY)
        if txbody is not None:
            prose += len(txbody.findall(A_P))
    return tables, prose


def read_table(data, slide=None, table=None):
    """Deck bytes -> declared table rows + stated inventory.

    The slide and the table are declared, never guessed; row order
    follows the declared a:tr order, never sorted. Absent cells are
    named in absent_cells; prose paragraphs are counted and stated,
    never read as data."""
    zf, slides = _open_deck(data)
    if slide is None:
        if len(slides) > 1:
            raise PptxRefusal(
                "deck carries %d slides (%s) — refused: the slide is "
                "declared, never guessed; declare slide=N"
                % (len(slides), slides))
        slide = slides[0]
        selection = "single slide stated implicitly, never guessed"
    else:
        selection = "declared by operator"
    if slide not in slides:
        raise PptxRefusal(
            "declared slide %d absent from the deck — refused: absence "
            "is not a value; the inventory is stated: slides %s"
            % (slide, slides))
    tables, prose = _read_slide(zf, slide)
    if not tables:
        raise PptxRefusal(
            "zero tables on declared slide %d (%d prose paragraphs "
            "stated) — refused: prose is never data; only a:tbl tables "
            "become rows" % (slide, prose))
    if table is None:
        if len(tables) > 1:
            raise PptxRefusal(
                "declared slide %d carries %d tables — refused: the "
                "table is declared, never guessed; declare table=N "
                "(1-based)" % (slide, len(tables)))
        table = 1
    if table < 1 or table > len(tables):
        raise PptxRefusal(
            "declared table %d absent from slide %d (%d tables stated) "
            "— refused: absence is not a value" % (table, slide,
                                                   len(tables)))
    grid = tables[table - 1]
    if not grid:
        raise PptxRefusal(
            "declared table %d on slide %d carries zero rows — refused: "
            "absence is not a value; a table without rows is not data"
            % (table, slide))
    headers = grid[0]
    for index, name in enumerate(headers, start=1):
        if name == "":
            raise PptxRefusal(
                "header cell at column %d of the declared table is "
                "empty — refused: absence is not a value; the operator "
                "declares headers upstream" % index)
    rows = grid[1:]
    absent = []
    for offset, row in enumerate(rows, start=2):
        for column, value in zip(headers, row):
            if value == "":
                absent.append("row %d column %s" % (offset, column))
    return {
        "headers": headers,
        "rows": rows,
        "absent_cells": absent,
        "slide": slide,
        "slide_selection": selection,
        "slides": len(slides),
        "tables_on_slide": len(tables),
        "table": table,
        "prose_paragraphs": prose,
    }


def _rows_to_csv(headers, rows):
    import csv as _csv
    buf = io.StringIO()
    writer = _csv.writer(buf, lineterminator="\n")
    writer.writerow(list(headers))
    for row in rows:
        writer.writerow(list(row))
    return buf.getvalue()


def validate(data, ruleset_name, slide=None, table=None):
    """Deck bytes -> declared a:tbl -> CSV text -> csvpath.validate.

    The slide and the table are declared, never guessed; row order
    follows the declared a:tr order, never sorted. The report is
    csvpath's report extended with the deck source: format, adapter,
    slide and table selection, the stated absence list, the stated
    prose count, and the stated merge posture.
    """
    deck = read_table(data, slide=slide, table=table)
    report = csvpath.validate(_rows_to_csv(deck["headers"], deck["rows"]),
                              ruleset_name)
    report["source"] = {
        "format": "pptx",
        "adapter": ADAPTER,
        "subset": SUBSET,
        "slide_declared": deck["slide"],
        "slide_selection": deck["slide_selection"],
        "slides": deck["slides"],
        "tables_on_slide": deck["tables_on_slide"],
        "table_declared": deck["table"],
        "rows": len(deck["rows"]),
        "absent_cells": deck["absent_cells"],
        "absence_stated": ("absence is not a value — an empty cell is "
                           "named here and its empty string fails the "
                           "pinned not_empty rule; never silently "
                           "filled"),
        "prose_paragraphs": deck["prose_paragraphs"],
        "text_extracted": EXTRACTS_TEXT_RUNS,
        "text_stated": ("prose is never data; only declared a:tbl "
                        "tables become rows — a validator is not a "
                        "slide renderer"),
        "merges_flattened": FLATTENS_MERGES,
        "merge_stated": ("gridSpan/rowSpan/hMerge/vMerge refuse naming "
                         "kind and cell — layout is not data; the "
                         "operator unmerges upstream"),
        "slide_order": ("declared authoring order of slideN parts, "
                        "never sorted by content"),
    }
    return report


def census():
    """Everything the demo pins is computed here."""
    return {
        "adapter": ADAPTER,
        "version": __version__,
        "refused_dependency": REFUSED_DEPENDENCY,
        "legacy_refused": LEGACY_FORMATS,
        "subset": SUBSET,
        "extracts_text_runs": EXTRACTS_TEXT_RUNS,
        "flattens_merges": FLATTENS_MERGES,
    }


__all__ = [
    "ADAPTER", "REFUSED_DEPENDENCY", "LEGACY_FORMATS", "SUBSET",
    "EXTRACTS_TEXT_RUNS", "FLATTENS_MERGES",
    "PptxError", "PptxRefusal",
    "read_table", "validate", "census",
]
