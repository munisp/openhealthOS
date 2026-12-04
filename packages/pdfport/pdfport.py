"""PDFPort clean-room document bridge (ADR-0096).

Ministries and facilities hand the estate PDF forms, not just CSV,
workbooks, and Word documents. A deterministic, declared subset of PDF
is the whole reader — xref tables (never streams), non-compressed
objects, literal and hex strings, and AcroForm /Fields with /T /V —
and csvpath's sha256-pinned rulesets are the whole validator. There is
exactly one adapter, stdlib-cleanroom, and it is not a degraded
fallback of anything.

Doctrines honoured:
- ADR-0005: stdlib-only packages. pypdf and pdfplumber are refused —
  not for licence, for dependency purity: a wheel would demand another
  amendment; the pinned subset needs none (REFUSED_DEPENDENCY pins
  this as data).
- The form is declared, never sniffed: only the catalog's AcroForm
  /Fields become rows. A PDF without an AcroForm refuses naming its
  page and text counts — prose is never data (EXTRACTS_TEXT_RUNS pins
  this as data).
- Absence is not a value: a field without /V is named in absent_fields
  and its empty row fails the pinned not_empty rule — absence is
  stated twice, never silently filled.
- Refusals name the doctrine: encrypted PDFs are
  operator-decrypts-upstream; xref streams and compressed object
  streams are operator-converts-upstream; scanned pages (no text
  layer) are operator-OCRs-upstream. The bridge never silently
  unwraps, unpacks, or recognises (OCR_FALLBACK pins this).
- The checksum is the contract: field order follows the declared
  /Fields array, never sorted; rows serialize deterministically into
  csvpath's pinned rulesets (ADR-0092/0093); any ruleset edit moves
  the pin and fails loudly.
"""

import io
import os
import re
import sys
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "csvpath"))
import csvpath  # noqa: E402

__version__ = "1.0.0"

# ---------------------------------------------------------------------------
# Adapter declaration. Like csvpath, xlsxport, and docxport there is no
# wheel and no external runtime: pypdf/pdfplumber are refused for
# dependency purity (ADR-0005), and this stdlib re-implementation is the
# ONLY adapter.
# ---------------------------------------------------------------------------

ADAPTER = "stdlib-cleanroom"
REFUSED_DEPENDENCY = ("pypdf (BSD) and pdfplumber — refused: not for "
                      "licence, for dependency purity (ADR-0005); the "
                      "pinned PDF subset needs no wheel")
LEGACY_FORMATS = ("encrypted PDFs, xref streams and compressed object "
                  "streams (PDF 1.5+), and scanned images — refused: the "
                  "operator decrypts, converts, or OCRs upstream; the "
                  "bridge never silently unwraps, unpacks, or recognises")

# The pinned subset is data, not implied by code.
SUBSET = ("PDF 1.4: xref tables (never streams), non-compressed objects, "
          "literal and hex strings, AcroForm /Fields with /T /V — "
          "anything beyond refuses naming the feature")

# Prose is never data — page text runs are counted and stated, never
# coerced into rows. Pinned as data.
EXTRACTS_TEXT_RUNS = False
# Scanned pages never fall back to OCR silently — pinned as data.
OCR_FALLBACK = False

RE_STARTXREF = re.compile(rb"startxref\s*(\d+)\s*%%EOF\s*$", re.DOTALL)
RE_XREF_HEAD = re.compile(rb"xref\s+(\d+)\s+(\d+)\s+")
RE_XREF_ENTRY = re.compile(rb"^(\d{10}) (\d{5}) (n|f) $", re.MULTILINE)
RE_TRAILER = re.compile(rb"trailer\s*<<", re.MULTILINE)
RE_REF = re.compile(rb"(\d+)\s+\d+\s+R")
RE_OBJ_HEAD = re.compile(rb"(\d+)\s+(\d+)\s+obj\b")
RE_TEXT_OPS = re.compile(rb"\bTj\b|\bTJ\b")
RE_LITERAL = re.compile(rb"\(((?:[^()\\]|\\.)*)\)")
RE_HEX = re.compile(rb"<([0-9A-Fa-f]+)>")


class PdfError(Exception):
    """Generic bridge failure."""


class PdfRefusal(PdfError):
    """Stated refusal — always names its reason."""


def _decode_literal(raw):
    """PDF literal-string bytes -> text. Escape sequences resolve; the
    result must be UTF-8 — encoding is declared, never sniffed."""
    out = bytearray()
    i = 0
    while i < len(raw):
        byte = raw[i]
        if byte == 0x5C and i + 1 < len(raw):  # backslash escape
            nxt = raw[i + 1]
            escapes = {ord("n"): 10, ord("r"): 13, ord("t"): 9,
                       ord("("): 40, ord(")"): 41, ord("\\"): 92}
            if nxt in escapes:
                out.append(escapes[nxt])
                i += 2
                continue
        out.append(byte)
        i += 1
    try:
        return bytes(out).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise PdfRefusal(
            "non-UTF-8 literal string at byte %d — refused: encoding is "
            "declared, never sniffed; the operator converts upstream"
            % exc.start)


def _decode_hex(raw):
    """PDF hex-string bytes -> text. UTF-16BE with BOM, else UTF-8 —
    declared, never sniffed."""
    body = bytes.fromhex(raw.decode("ascii"))
    try:
        if body.startswith(b"\xfe\xff"):
            return body[2:].decode("utf-16-be")
        return body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise PdfRefusal(
            "non-UTF-8 hex string at byte %d — refused: encoding is "
            "declared, never sniffed; the operator converts upstream"
            % exc.start)


def _named_value(body, key, required, index):
    """Extract /key's value from an object dict body. Literal strings,
    hex strings, name objects, and numbers are the pinned subset;
    anything else refuses naming the feature. required pins absence as
    a refusal; optional absence returns None (stated upstream)."""
    match = re.search(rb"/%s\s*(?=[(/<\[\-+0-9])" % key, body)
    if match is None:
        if required:
            raise PdfRefusal(
                "unnamed field at index %d (no /%s) — refused: absence "
                "is not a value" % (index, key))
        return None
    tail = body[match.end():]
    if tail.startswith(b"("):
        literal = RE_LITERAL.match(tail)
        if literal is None:
            raise PdfRefusal(
                "unbalanced literal string at field %d — refused "
                "fail-closed" % index)
        return _decode_literal(literal.group(1))
    if tail.startswith(b"<"):
        if tail.startswith(b"<<"):
            raise PdfRefusal(
                "dictionary value at field %d /%s — refused: nested "
                "values are beyond the pinned subset; the operator "
                "converts upstream" % (index, key))
        hexed = RE_HEX.match(tail)
        if hexed is None:
            raise PdfRefusal(
                "malformed hex string at field %d — refused fail-closed"
                % index)
        return _decode_hex(hexed.group(1))
    if tail.startswith(b"/"):
        name = re.match(rb"/([A-Za-z0-9]+)", tail)
        if name is None:
            raise PdfRefusal(
                "malformed name object at field %d — refused "
                "fail-closed" % index)
        return name.group(1).decode("ascii")
    number = re.match(rb"[-+0-9][0-9.]*", tail)
    if number is not None:
        return number.group(0).decode("ascii")
    raise PdfRefusal(
        "value kind at field %d /%s beyond the pinned subset — refused: "
        "the operator converts upstream" % (index, key))


def _parse_xref(data):
    """startxref -> xref TABLE entries + trailer. Xref streams (PDF
    1.5+) refuse naming the doctrine; corrupt offsets refuse, never
    crash."""
    sx = RE_STARTXREF.search(data)
    if sx is None:
        raise PdfRefusal(
            "no startxref at tail — refused: the trailer is corrupt or "
            "absent; the format is declared, never sniffed")
    offset = int(sx.group(1))
    head = RE_XREF_HEAD.match(data, offset)
    if head is None:
        raise PdfRefusal(
            "startxref does not land on an xref table — refused: xref "
            "streams are operator-converts-upstream; %s" % LEGACY_FORMATS)
    first, count = int(head.group(1)), int(head.group(2))
    if first != 0:
        raise PdfRefusal(
            "xref subsection not starting at 0 — refused: multiple "
            "subsections are beyond the pinned subset; the operator "
            "converts upstream")
    entries = {}
    pos = head.end()
    index = first
    for line in data[pos:].split(b"\n")[:count]:
        entry = RE_XREF_ENTRY.match(line)
        if entry is None:
            break
        if entry.group(3) == b"n":
            entries[index] = int(entry.group(1))
        index += 1
    rest = data[pos:]
    trailer = RE_TRAILER.search(rest)
    if trailer is None:
        raise PdfRefusal(
            "no trailer dictionary after the xref table — refused "
            "fail-closed")
    trailer_body = rest[trailer.end():rest.find(b">>", trailer.end()) + 2]
    if b"/Encrypt" in trailer_body:
        raise PdfRefusal(
            "encrypted PDF — refused: the operator decrypts upstream; "
            "the bridge never silently unwraps; %s" % LEGACY_FORMATS)
    root = re.search(rb"/Root\s+(\d+)\s+\d+\s+R", trailer_body)
    if root is None:
        raise PdfRefusal(
            "trailer carries no /Root — refused fail-closed")
    return entries, int(root.group(1))


def _objects(data, entries):
    """xref entries -> object bodies, offsets verified. Compressed
    object streams refuse naming the doctrine — never silently
    unpacked."""
    objects = {}
    for number, offset in entries.items():
        if number == 0:
            continue
        head = RE_OBJ_HEAD.match(data, offset)
        if head is None or int(head.group(1)) != number:
            raise PdfRefusal(
                "xref offset for object %d is corrupt — refused "
                "fail-closed" % number)
        end = data.find(b"endobj", offset)
        if end == -1:
            raise PdfRefusal(
                "object %d never closes — refused fail-closed" % number)
        objects[number] = data[offset:end]
    for number, body in objects.items():
        if b"/ObjStm" in body:
            raise PdfRefusal(
                "compressed object stream at object %d — refused: the "
                "operator converts upstream; the bridge never silently "
                "unpacks; %s" % (number, LEGACY_FORMATS))
    return objects


def _count_text_runs(objects):
    """Content streams -> counted text-showing operators. FlateDecode
    inflates via zlib; any other filter refuses naming the filter —
    never silently skipped. Returns (text_runs, pages)."""
    pages = 0
    runs = 0
    for number, body in objects.items():
        if b"/Type /Page" in body or b"/Type/Page" in body:
            if b"/Type /Pages" not in body and b"/Type/Pages" not in body:
                pages += 1
                contents = re.search(rb"/Contents\s*", body)
                refs = []
                if contents is not None:
                    chunk = body[contents.end():]
                    if chunk.startswith(b"["):
                        chunk = chunk[:chunk.find(b"]") + 1]
                        refs = RE_REF.findall(chunk)
                    else:
                        single = re.match(rb"(\d+)\s+\d+\s+R", chunk)
                        refs = [single.group(1)] if single else []
                for ref in refs:
                    stream = objects.get(int(ref), b"")
                    marker = stream.find(b"stream")
                    if marker == -1:
                        raise PdfRefusal(
                            "content object %s carries no stream — "
                            "refused fail-closed"
                            % ref.decode("ascii"))
                    dictionary = stream[:marker]
                    content = stream[marker + len("stream"):]
                    content = content.split(b"endstream")[0].strip(b"\r\n")
                    filters = re.findall(rb"/([A-Za-z0-9]+Decode)",
                                         dictionary)
                    if filters:
                        if filters != [b"FlateDecode"]:
                            raise PdfRefusal(
                                "content filter %s — refused: filters "
                                "beyond FlateDecode are operator-converts"
                                "-upstream; never silently skipped"
                                % b"/".join(filters).decode("ascii"))
                        try:
                            content = zlib.decompress(content)
                        except zlib.error as exc:
                            raise PdfRefusal(
                                "corrupt FlateDecode stream — refused "
                                "fail-closed: %s" % exc)
                    runs += len(RE_TEXT_OPS.findall(content))
    return runs, pages


def read_document(data):
    """Document bytes -> {fields, absent_fields, pages, text_runs,
    pdf_version}. Deterministic: same bytes, same rows, same order —
    field order follows the declared /Fields array, never sorted.
    Absent /V values are named in absent_fields; text runs are counted
    and stated, never read as data."""
    if isinstance(data, str):
        raise PdfRefusal(
            "pdfport reads document BYTES — text goes to csvpath "
            "directly; the format is declared, never sniffed")
    if not data.startswith(b"%PDF-"):
        raise PdfRefusal(
            "no %PDF- signature — refused: this is not a PDF document "
            "and the format is never sniffed")
    version = data[5:8].decode("ascii", "replace")
    entries, root_number = _parse_xref(data)
    objects = _objects(data, entries)
    catalog = objects.get(root_number)
    if catalog is None or b"/Catalog" not in catalog:
        raise PdfRefusal(
            "/Root object %d is not a catalog — refused fail-closed"
            % root_number)
    text_runs, pages = _count_text_runs(objects)
    acroform = re.search(rb"/AcroForm\s+(\d+)\s+\d+\s+R", catalog)
    if acroform is None:
        if text_runs == 0:
            raise PdfRefusal(
                "scanned PDF: %d pages, zero text runs, zero AcroForm "
                "fields — refused: the operator OCRs upstream; the "
                "bridge never silently recognises; prose is never data"
                % pages)
        raise PdfRefusal(
            "document carries zero AcroForm fields (%d pages, %d text "
            "runs stated) — refused: prose is never data; only /Fields "
            "become rows" % (pages, text_runs))
    form_body = objects.get(int(acroform.group(1)))
    if form_body is None:
        raise PdfRefusal(
            "/AcroForm object %s absent — refused fail-closed"
            % acroform.group(1).decode("ascii"))
    array = re.search(rb"/Fields\s*\[(.*?)\]", form_body, re.DOTALL)
    if array is None:
        raise PdfRefusal(
            "/AcroForm carries no /Fields array — refused fail-closed")
    refs = RE_REF.findall(array.group(1))
    fields = []
    absent = []
    for index, ref in enumerate(refs):
        body = objects.get(int(ref))
        if body is None:
            raise PdfRefusal(
                "field object %s absent — refused fail-closed"
                % ref.decode("ascii"))
        if b"/Kids" in body:
            raise PdfRefusal(
                "nested field tree at field %d — refused: nesting is "
                "layout, not data; the operator flattens upstream"
                % index)
        name = _named_value(body, b"T", required=True, index=index)
        value = _named_value(body, b"V", required=False, index=index)
        if value is None:
            absent.append(name)
            value = ""
        fields.append((name, value))
    if not fields:
        raise PdfRefusal(
            "/Fields array is empty — refused: absence is not a value; "
            "only named fields become rows")
    return {
        "fields": fields,
        "absent_fields": absent,
        "pages": pages,
        "text_runs": text_runs,
        "pdf_version": version,
    }


def _rows_to_csv(fields):
    import csv as _csv
    buf = io.StringIO()
    writer = _csv.writer(buf, lineterminator="\n")
    writer.writerow(["field_name", "field_value"])
    for name, value in fields:
        writer.writerow([name, value])
    return buf.getvalue()


def validate(data, ruleset_name):
    """Document bytes -> AcroForm /Fields -> CSV text -> csvpath.validate.

    The form is declared, never sniffed; field order follows the
    declared /Fields array, never sorted. The report is csvpath's
    report extended with the document source: format, adapter, PDF
    version, page and text-run counts, the stated absence list, and
    the stated prose/OCR posture.
    """
    document = read_document(data)
    report = csvpath.validate(_rows_to_csv(document["fields"]),
                              ruleset_name)
    report["source"] = {
        "format": "pdf",
        "adapter": ADAPTER,
        "pdf_version": document["pdf_version"],
        "subset": SUBSET,
        "pages": document["pages"],
        "fields": len(document["fields"]),
        "absent_fields": document["absent_fields"],
        "absence_stated": ("absence is not a value — a field without "
                           "/V is named here and its empty row fails "
                           "the pinned not_empty rule; never silently "
                           "filled"),
        "text_runs": document["text_runs"],
        "text_extracted": EXTRACTS_TEXT_RUNS,
        "text_stated": ("prose is never data; only AcroForm /Fields "
                        "become rows — a validator is not a document "
                        "renderer"),
        "ocr_fallback": OCR_FALLBACK,
        "ocr_stated": ("scanned pages are operator-OCRs-upstream — the "
                       "bridge never silently recognises"),
        "field_order": ("declared /Fields array order, never sorted"),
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
        "ocr_fallback": OCR_FALLBACK,
    }


__all__ = [
    "ADAPTER", "REFUSED_DEPENDENCY", "LEGACY_FORMATS", "SUBSET",
    "EXTRACTS_TEXT_RUNS", "OCR_FALLBACK",
    "PdfError", "PdfRefusal",
    "read_document", "validate", "census",
]
