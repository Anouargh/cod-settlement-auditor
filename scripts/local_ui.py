"""Start a private, single-user COD review on IPv4 loopback."""
import base64
import csv
import io
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile

import audit_cod
import import_net
import map_cod
import readiness
import invoice
import workbook

HERE = Path(__file__).resolve().parent
LIMIT = 2 * 1024**2
MAX_BODY = 9 * 1024**2
MODES = {
    "import": ("import_net.py", ("orders", "lines", "payouts", "config"), "import.json"),
    "gross": ("audit_cod.py", ("orders", "remittances"), "audit.json"),
    "mapped": ("map_cod.py", ("orders", "remittances", "config"), "preview.json"),
    "net": ("settle_cod.py", ("orders", "lines", "payouts"), "settlement.json"),
}
STATIC = {"/language.js": ("language.js", "text/javascript"), "/wizard.js": ("wizard.js", "text/javascript"), "/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}


def attachment(item):
    data = base64.b64decode(item["data"], validate=True)
    if not data or len(data) > LIMIT:
        raise workbook.InputError("Choose a nonempty file up to 2 MiB.")
    return data


def inspect_csv(item):
    """Return headers or explicitly selected categorical values, never sample rows."""
    encoding, delimiter = item["encoding"], item["delimiter"]
    if encoding not in map_cod.ENCODINGS or delimiter not in (",", ";", "\t"):
        raise workbook.InputError("Choose an encoding and delimiter.")
    gross = item.get("gross") is True
    raw = attachment(item)
    if item["type"] == "xlsx":
        sheet = item.get("sheet")
        if not gross or not sheet or encoding != "utf-8-sig" or delimiter != ",":
            raise workbook.InputError("Choose a visible sheet for gross mapping.")
        requested = item.get("categories", {})
        index = requested.get("status", -1)
        if type(index) is not int or index < -1 or set(requested) - {"status"}:
            raise workbook.InputError("Select a valid status column.")
        raw, _ = workbook.read(raw, "orders", sheet, inspect_status=index)
    elif item["type"] != "csv":
        raise workbook.InputError("Choose CSV or TSV.")
    reader = csv.reader(io.StringIO(map_cod.decode_csv(raw, encoding), newline=""),
                        delimiter=delimiter, strict=True)
    try:
        names = next(reader, [])
    except csv.Error:
        raise workbook.InputError("Malformed header. Check quoting.") from None
    minimum = 4 if gross else 5
    if len(names) == 1:
        raise workbook.InputError("Only one column found. Check the delimiter.")
    if len(set(names)) != len(names):
        raise workbook.InputError("Duplicate headers. Give each column a unique name.")
    if len(names) < minimum:
        raise workbook.InputError(f"Missing columns. At least {minimum} are required.")
    if len(names) > 80 or any(not map_cod.label(n) or len(n) > 100 for n in names):
        raise workbook.InputError("Use up to 80 nonempty headers of at most 100 characters.")
    if "categories" not in item:
        return {"headers": names}
    columns = item["categories"]
    if (not isinstance(columns, dict) or set(columns) not in ({"status"}, {"status", "kind"})
            or len(set(columns.values())) != len(columns)
            or any(type(i) is not int or not 0 <= i < len(names) for i in columns.values())):
        raise workbook.InputError("Select distinct status and transaction columns.")
    values = {k: set() for k in columns}
    count = 0
    for count, (line, row) in enumerate(audit_cod.csv_records(reader, {}), 1):
        if count > import_net.MAX_ROWS or len(row) != len(names):
            raise workbook.InputError(f"Check column count at line {line} and the 10,000-row limit.")
        for key, index in columns.items():
            value = row[index]
            values[key].add(value)
            if not map_cod.label(value) or len(value) > 80 or len(values[key]) > 32:
                raise workbook.InputError("Check category columns. Use 1–32 distinct short labels.")
    if not count:
        raise workbook.InputError("A header alone cannot establish payment evidence.")
    return {"values": {k: sorted(v) for k, v in values.items()}}


def convert(item, role, mode, spec=None):
    raw = attachment(item)
    info = {"source_sha256": hashlib.sha256(raw).hexdigest()}
    if item["type"] == "xlsx" and role != "config":
        sheet = item.get("sheet")
        if not isinstance(sheet, str) or not sheet:
            raise workbook.InputError("Select a worksheet for each workbook.")
        raw, rows = workbook.read(raw, role, sheet, spec)
        info.update(worksheet=sheet, converted_csv_sha256=hashlib.sha256(raw).hexdigest(),
                    row_reference="CSV line N = worksheet row N, including header",
                    last_row=rows)
    elif item["type"] != ("json" if role == "config" else "csv"):
        raise workbook.InputError("Check the selected file types. Use CSV, plain XLSX and mapping JSON.")
    return raw, info


def gross_result(data, reports):
    """For the visual workflow release balances only after a matching preview."""
    raw = json.loads(reports["preview.json"])
    audit = raw["preview_audit"]
    ready = raw["review"]["inputs_complete"]
    issues = [{k: v for k, v in issue.items() if k != "amount"} for issue in audit["issues"]]
    preview = {"currency": data["currency"], "sources": {}, "issues": issues}
    for role, source in raw["sources"].items():
        ready = ready and source["input_rows"] > 0
        accepted = audit["inputs"][role]["accepted_sources"]
        rows, rejected = [], []
        for rec in source["records"]:
            key = rec.get("accepted_id")
            if key is not None:
                entry = accepted[key]
                rows.append(dict(source_end_line=rec["source_end_line"], preview_line=rec["preview_line"], id=key,
                                 amount=entry["amount"], **{k: entry[k] for k in
                                 ("status", "order_id") if k in entry}))
            else:
                rejected.append(dict(source_end_line=rec["source_end_line"], preview_line=rec["preview_line"]))
        preview["sources"][role] = dict(rows=rows, distinct_ids=len(accepted),
                                         ignored=source["ignored_extra_columns"],
                                         rejected=source["rejected_rows"], rejected_references=rejected)
        for issue in issues:
            if issue["source"] != role:
                continue
            if "line" in issue:
                issue["source_end_line"] = source["records"][issue["line"] - 2]["source_end_line"]
            if "lines" in issue:
                issue["source_end_lines"] = [source["records"][n - 2]["source_end_line"]
                                             for n in issue["lines"]]
    preview["status"] = "ready_for_review" if ready else "blocked"
    if ready:
        # sources.json binds raw bytes, sheets, converted CSVs and mapping bytes.
        payload = reports["sources.json"] + json.dumps(preview, sort_keys=True)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        if data.get("confirm") is not None:
            if data.get("confirmed") is not True or data["confirm"] != digest:
                raise workbook.InputError("Preview expired. Review and confirm the exact files again.")
            return {"report": "preview.json", "reports": reports}
        preview["confirmation"] = digest
    return {"report": "gross-preview.json", "reports": {
        "gross-preview.json": json.dumps(preview, indent=2),
        "sources.json": reports["sources.json"]}}


def run(data, folder):
    visual_gross = data["mode"] == "grossWizard"
    mode = "mapped" if visual_gross else data["mode"]
    script, roles, report = MODES[mode]
    currency = data["currency"]
    if not re.fullmatch("[A-Z]{3}", currency) or (not visual_gross and data["confirmed"] is not True):
        raise workbook.InputError("Confirm the basis and enter a three-letter currency.")
    if set(data["files"]) != set(roles):
        raise workbook.InputError("Supply exactly the required files.")
    out = folder / "reports"
    command = ([sys.executable, "--engine", script] if getattr(sys, "frozen", False)
               else [sys.executable, str(HERE / script)])
    command.extend(["--out-dir", str(out)])
    lineage = {}
    config = {}
    if mode in ("mapped", "import") and any(f["type"] == "xlsx" for f in data["files"].values()):
        mapping = attachment(data["files"]["config"])
        if len(mapping) > 65536:
            raise workbook.InputError("Mapping JSON exceeds 64 KiB.")
        config = json.loads(mapping.decode("utf-8-sig"), object_pairs_hook=map_cod.unique_object)
        (map_cod if mode == "mapped" else import_net).validate(config)
    for role in roles:
        raw, lineage[role] = convert(data["files"][role], role, mode, config.get(role))
        if role == "config" and mode != "import":
            if len(raw) > 65536:
                raise workbook.InputError("Mapping JSON exceeds 64 KiB.")
            cfg = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=map_cod.unique_object)
            map_cod.validate(cfg)
            if visual_gross and any("ignore" not in cfg[r] for r in ("orders", "remittances")):
                raise workbook.InputError("Assign or explicitly ignore every column.")
            if cfg["currency"] != currency:
                raise workbook.InputError("Mapping currency differs from your declaration.")
        path = folder / role
        path.write_bytes(raw)
        command.extend(["--" + role, str(path)])
    if mode != "mapped":
        command.extend(["--currency", currency])
    if mode in ("net", "import"):
        if not re.fullmatch(r"[1-9][0-9]{3}-(0[1-9]|1[0-2])", data["period"]):
            raise workbook.InputError("Enter the settlement month as YYYY-MM.")
        if data["coverage"] not in ("complete", "incomplete") or data["deductions"] is not True:
            raise workbook.InputError("Confirm eligible deductions and declare coverage.")
        command.extend(["--period", data["period"], "--coverage", data["coverage"],
                        "--basis", "gross-to-net", "--deductions", "eligible-fees-and-courier-refunds"])
    if mode == "import" and config:
        binding = hashlib.sha256(json.dumps(lineage, sort_keys=True).encode()).hexdigest()
        command.extend(["--workbook-digest", binding])
    if mode == "import" and data.get("confirm") is not None:
        if not re.fullmatch("[0-9a-f]{64}", data["confirm"]):
            raise workbook.InputError("Preview the import again.")
        command.extend(["--confirm", data["confirm"]])
    proc = subprocess.run(command, capture_output=True, timeout=30)
    if proc.returncode not in (0, 2) or not (out / report).is_file():
        if mode in ("gross", "net") and b"header" in proc.stderr:
            # Only return a known category. Never relay an OS error or a source value.
            for category in (b"duplicate headers", b"malformed header", b"incorrect header order"):
                if category in proc.stderr:
                    raise workbook.InputError("Canonical CSV: " + category.decode() + ". Check the template.")
            raise workbook.InputError("Extra or missing headers. Use canonical order or choose mapping.")
        if mode == "mapped" and proc.stderr.startswith(b"Mapping failed: "):
            raise workbook.InputError(proc.stderr.decode().strip())
        raise workbook.InputError("Check UTF-8, exact headers, CSV quoting, mapping and row limits.")
    if sum(p.stat().st_size for p in out.iterdir()) > 16 * 1024**2:
        raise workbook.InputError("Report exceeds 16 MiB. Use the command line.")
    reports = {p.name: p.read_bytes().decode("utf-8") for p in out.iterdir()}
    reports["sources.json"] = json.dumps(lineage, indent=2)
    if visual_gross:
        return gross_result(data, reports)
    if "settlement.json" in reports:
        report = "settlement.json"
    return {"report": report, "reports": reports}


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def log_message(self, *args):
        pass

    def reply(self, status, body=b"", mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'"
                         "; script-src 'self'; style-src 'self'; connect-src 'self'; "
                         "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def valid(self):
        return (self.headers.get_all("Host") == [self.server.host]
                and self.headers.get_all("Origin", [self.server.origin]) == [self.server.origin])

    def do_GET(self):
        if not self.valid() or self.path not in STATIC:
            return self.reply(404)
        name, mime = STATIC[self.path]
        self.reply(200, (HERE / "ui" / name).read_bytes(), mime)

    def do_POST(self):
        if (not self.valid() or self.headers.get("Origin") != self.server.origin
                or self.path not in ("/run", "/sheets", "/inspect", "/readiness", "/invoice", "/stop")
                or not secrets.compare_digest(self.headers.get("X-Session", "").encode(),
                                              self.server.token.encode())
                or self.headers.get("Content-Type") != "application/json"
                or self.headers.get_all("Transfer-Encoding")):
            return self.reply(403)
        sizes = self.headers.get_all("Content-Length", [])
        if len(sizes) != 1 or not re.fullmatch("[0-9]{1,8}", sizes[0]) or int(sizes[0]) > MAX_BODY:
            return self.reply(413)
        try:
            data = json.loads(self.rfile.read(int(sizes[0])).decode("utf-8"))
            if self.path == "/stop":
                if data != {"stop": True}:
                    return self.reply(400)
                self.server.stopping = True
                result = {"stopping": True}
            elif self.path == "/invoice":
                if data["type"] != "pdf" or data["confirmed"] is not True:
                    raise workbook.InputError("Choose a PDF and confirm full deliveries.")
                result = invoice.inspect(attachment(data), data["layout"], data["decimal"],
                                         data["currency"], data["period"])
            elif self.path == "/readiness":
                if data["type"] != "csv":
                    raise workbook.InputError("Choose CSV or TSV for this check.")
                try:
                    result = readiness.inspect(attachment(data), data["encoding"], data["delimiter"])
                except map_cod.MappingError:
                    raise
                except (ValueError, csv.Error):
                    raise workbook.InputError("Check encoding, delimiter, unique headers and CSV limits.") from None
            elif self.path == "/inspect":
                result = inspect_csv(data)
            elif self.path == "/sheets":
                result = {"sheets": workbook.read(attachment(data), None)}
            else:
                with tempfile.TemporaryDirectory() as folder:
                    result = run(data, Path(folder))
            body = json.dumps(result).encode()
        except Exception as exc:
            message = "Invalid file or request. Check the template, workbook and declarations."
            if isinstance(exc, (workbook.InputError, map_cod.MappingError)):
                message = str(exc)
            return self.reply(400, json.dumps({"error": message}).encode())
        self.reply(200, body)


def server():
    http = HTTPServer(("127.0.0.1", 0), Handler)
    http.host = f"127.0.0.1:{http.server_port}"
    http.origin = "http://" + http.host
    http.token = secrets.token_urlsafe(32)
    return http


def serve(open_browser=False):
    with server() as http:
        print(f"Open {http.origin}/#{http.token} in your browser. Press Ctrl+C to stop.", flush=True)
        if open_browser:
            import threading
            import webbrowser
            threading.Thread(target=webbrowser.open, args=(f"{http.origin}/#{http.token}",),
                             daemon=True).start()
        try:
            http.stopping = False
            http.timeout = 0.5
            while not http.stopping:
                http.handle_request()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    serve(sys.argv[1:] == ["--open"])
