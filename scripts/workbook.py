"""Restricted, value-only XLSX import for the local UI."""
import csv
import io
import re
import zipfile
from xml.etree import ElementTree as ET

import audit_cod
from settle_cod import HEADERS

PART = re.compile(
    r"\[Content_Types\]\.xml|_rels/\.rels|docProps/(?:app|core|custom)\.xml|"
    r"xl/(?:workbook|sharedStrings|styles|theme/theme[0-9]+|worksheets/sheet[0-9]+)\.xml|"
    r"xl/_rels/workbook\.xml\.rels"
)
MAX_ROWS = 5001
MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


class InputError(ValueError):
    """A static, user-safe validation message."""


def preflight(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = archive.infolist()
        if len(members) > 64 or sum(m.file_size for m in members) > 8 * 1024**2:
            raise InputError("Workbook exceeds 64 parts or 8 MiB expanded.")
        seen = set()
        for part in members:
            name = part.filename
            if (not PART.fullmatch(name) or name in seen or name != part.orig_filename
                    or part.flag_bits & 1 or part.compress_type not in (0, 8)):
                raise InputError("Only plain .xlsx files without links or embedded objects are supported.")
            seen.add(name)
            xml = archive.read(part).decode("utf-8-sig")
            if "\x00" in xml or "<!" in xml or re.search(
                r"macroenabled|vbaproject|externallink|oleobject|activex", xml, re.I
            ):
                raise InputError("Unsafe workbook XML or active content.")
            if re.search(r"""encoding\s*=\s*['"](?!utf-8['"])""", xml[:200], re.I):
                raise InputError("Workbook XML must use UTF-8.")
            root = ET.fromstring(xml)
            if name.startswith("xl/worksheets/") and root.tag != MAIN + "worksheet":
                raise InputError("Expected a plain worksheet.")
            if name == "xl/workbook.xml":
                titles = [e.get("name", "").casefold() for e in root.iter(MAIN + "sheet")]
                if not titles or "" in titles or len(titles) != len(set(titles)):
                    raise InputError("Expected unique worksheet names.")
            if name == "[Content_Types].xml" and not any(
                e.get("PartName") == "/xl/workbook.xml" and e.get("ContentType") ==
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"
                for e in root
            ):
                raise InputError("Only standard .xlsx workbooks are supported.")
            for e in root.iter():
                tag = e.tag.rsplit("}", 1)[-1]
                if tag in ("f", "formula", "formula1", "formula2", "calculatedColumnFormula", "definedName", "mergeCell", "hyperlink",
                           "externalReference", "oleObject", "drawing", "tableParts"):
                    raise InputError("Remove formulas, links and merged cells from all sheets.")
                if tag in ("Override", "Default") and re.search(
                        "macro|vba|activex|oleobject|external", e.get("ContentType", ""), re.I):
                    raise InputError("Unsupported workbook content.")
                if tag == "Relationship":
                    target = e.get("Target", "")
                    if (e.get("TargetMode", "Internal") != "Internal"
                            or not PART.fullmatch(target.removeprefix("/"))
                            and not PART.fullmatch("xl/" + target)
                            or e.get("Type", "").rsplit("/", 1)[-1] not in
                            ("worksheet", "officeDocument", "core-properties", "extended-properties",
                             "custom-properties", "styles", "sharedStrings", "theme")):
                        raise InputError("External or unsupported workbook relationship.")
                if tag == "row" and (not re.fullmatch("[1-9][0-9]{0,3}", e.get("r", ""))
                                     or int(e.get("r")) > MAX_ROWS):
                    raise InputError("Workbook rows must be numbered 1 to 5001.")
                if tag == "c" and not re.fullmatch("[A-Z][1-9][0-9]{0,3}", e.get("r", "")):
                    raise InputError("Workbook exceeds 26 columns or has invalid coordinates.")


def read(raw, role, sheet=None, spec=None, *, inspect_status=None):
    try:
        import openpyxl
    except ImportError:
        raise InputError("Excel needs optional openpyxl 3.1.5. Use CSV or see README.") from None
    if openpyxl.__version__ != "3.1.5":
        raise InputError("Use tested openpyxl 3.1.5 or export CSV.")
    preflight(raw)
    book = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=False,
                                  keep_links=False)
    try:
        names = [ws.title for ws in book if ws.sheet_state == "visible"]
        if not names or len(set(n.casefold() for n in names)) != len(names):
            raise InputError("No unambiguous visible worksheet.")
        if sheet is None:
            return names
        if not sheet or sheet not in names:
            raise InputError("Choose a visible worksheet explicitly.")
        ws = book[sheet]
        # Inspect original numeric tokens before openpyxl converts them to floats.
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            root = ET.fromstring(archive.read(ws._worksheet_path))
        fields = {"orders": audit_cod.ORDER_FIELDS, "remittances": audit_cod.PAY_FIELDS,
                  **{k: v.split(",") for k, v in HEADERS.items()}}[role]
        if inspect_status is not None:
            # Read only headings (-1) or the explicitly selected text status.
            # The full conversion repeats validation for all mapped columns.
            spec = {"columns": {}, "delimiter": ","}
        if spec:
            if spec.get("encoding", "utf-8-sig") != "utf-8-sig":
                raise InputError("For Excel use utf-8-sig in the mapping.")
            # Resolve headers before authorizing any numeric cell as money.
            ws.reset_dimensions()
            row = next(ws.iter_rows(max_row=1), ())
            names = [c.value for c in row]
            if not names or any(not isinstance(n, str) or not n.strip() or n != n.strip()
                                or not n.isprintable() for n in names):
                raise InputError("Use nonempty text headers without surrounding spaces.")
            if len(set(names)) != len(names):
                raise InputError("Duplicate headers. Give each column a unique name.")
            columns = {v: k for k, v in spec["columns"].items()}
            if set(columns) - set(names):
                raise InputError("Missing configured headers. Check the worksheet and mapping.")
            if "ignore" in spec and set(names) - set(columns) != set(spec["ignore"]):
                raise InputError("Extra or missing headers. Check the ignored column list.")
            fields = [columns.get(n) for n in names]
            if inspect_status is not None and inspect_status >= 0:
                if inspect_status >= len(names):
                    raise InputError("Select a valid status column.")
                fields[inspect_status] = "status"
        money_fields = {"amount", "collection", "eligible_fee", "courier_paid_refund"}
        for column in root.iter(MAIN + "col"):
            first, last = int(column.get("min", "0")), int(column.get("max", "0"))
            if not 1 <= first <= last <= 16384:
                raise InputError("Invalid worksheet column range.")
            if first <= len(fields) and (column.get("hidden", "0") not in ("0", "false")
                                         or float(column.get("width", "1")) <= 0):
                raise InputError("Unhide all required worksheet columns before importing.")
        rows = root.findall(f"{MAIN}sheetData/{MAIN}row")
        if not rows or len(rows) > MAX_ROWS or len(root.findall(MAIN + "sheetData")) != 1:
            raise InputError("Expected one worksheet table with headers in row 1.")
        if any(e.get("zeroHeight", "0") not in ("0", "false")
               for e in root.iter(MAIN + "sheetFormatPr")):
            raise InputError("Unhide worksheet rows before importing.")
        numbers = {}
        if len(root.findall(".//" + MAIN + "row")) != len(rows):
            raise InputError("Invalid nested worksheet rows.")
        for i, row in enumerate(rows, 1):
            if row.get("r") != str(i) or row.get("hidden", "0") != "0" or float(row.get("ht", "1")) <= 0:
                raise InputError(f"Row {i}: gaps or hidden rows are unsupported.")
            cells = row.findall(MAIN + "c")
            if len(cells) != len(fields):
                raise InputError(f"Row {i}: expected {len(fields)} columns.")
            for j, cell in enumerate(cells):
                if cell.get("r") != f"{chr(65+j)}{i}":
                    raise InputError(f"Row {i}: missing or unordered cells.")
                if i > 1 and fields[j] is None:
                    continue
                if cell.get("t", "n") == "n":
                    token = cell.findtext(MAIN + "v", "")
                    if i == 1 or fields[j] not in money_fields:
                        raise InputError(f"Row {i}: use text for IDs, dates and labels.")
                    if not audit_cod.AMOUNT.fullmatch(token) or len(cell) != 1:
                        raise InputError(f"Row {i}: use plain amounts with at most two decimals.")
                    numbers[i, j] = token
                elif cell.get("t") == "s" and not re.fullmatch(
                        "[0-9]{1,7}", cell.findtext(MAIN + "v", "")):
                    raise InputError(f"Row {i}: invalid shared text index.")
                elif cell.get("t") not in ("inlineStr", "s", "str"):
                    raise InputError(f"Row {i}: unsupported cell type.")
        ws.reset_dimensions()
        output = io.StringIO(newline="")
        writer = csv.writer(output, delimiter=spec["delimiter"] if spec else ",")
        count = 0
        for count, row in enumerate(ws.iter_rows(), 1):
            values = []
            for j, (field, cell) in enumerate(zip(fields, row, strict=True)):
                if count > 1 and field is None:
                    values.append("")
                    continue
                value = cell.value
                if (count, j) in numbers:
                    if cell.data_type != "n" or cell.number_format not in (
                            "General", "0", "0.00", "#,##0.00", "#,##0"):
                        raise InputError(f"Row {count}: ambiguous amount format.")
                    value = numbers[count, j]
                    if cell.number_format in ("0", "#,##0") and audit_cod.cents(value) % 100:
                        raise InputError(f"Row {count}: remove display rounding.")
                    if spec:
                        value = value.replace(".", spec["decimal"])
                if spec and field in money_fields and count > 1 and isinstance(value, str):
                    # Permit explicit non-breaking grouping in mapped text amounts.
                    printable = value.replace("\u00a0", " ").replace("\u202f", " ").isprintable()
                else:
                    printable = isinstance(value, str) and value.isprintable()
                if not printable or not value or len(value) > 1024:
                    raise InputError(f"Row {count}: use nonempty single-line text.")
                if not spec and count > 1 and field == "amount" and not audit_cod.AMOUNT.fullmatch(value):
                    raise InputError(f"Row {count}: invalid amount.")
                values.append(value)
            if count == 1 and values != (names if spec else fields):
                raise InputError("Row 1 must match " + ",".join(fields))
            writer.writerow(values)
            if output.tell() > 2 * 1024**2:
                raise InputError("Converted worksheet exceeds 2 MiB.")
        if count != len(rows):
            raise InputError("Inconsistent worksheet row count.")
        result = output.getvalue().encode()
        if len(result) > 2 * 1024**2:
            raise InputError("Converted worksheet exceeds 2 MiB.")
        return result, count
    finally:
        book.close()
