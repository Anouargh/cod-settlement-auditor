"""Public CLI and loopback regressions for the consolidated candidate."""
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_ui import LocalServer, upload, openpyxl, gross

ROOT = Path("fixtures")


def settings():
    return json.loads((ROOT/"mapping.json").read_bytes())


class Localized(unittest.TestCase):
    def invoke(self, data, config, code=1):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source = folder/"orders"
            source.write_bytes(data)
            path = folder/"mapping"
            path.write_text(json.dumps(config))
            out = folder/"result"
            result = subprocess.run([sys.executable, "scripts/map_cod.py", "--config", path,
                                     "--orders", source, "--remittances", ROOT/"export-payments.tsv",
                                     "--out-dir", out], capture_output=True)
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertEqual(data, source.read_bytes())
            self.assertNotIn(b"CANARY", result.stderr)
            if code == 1:
                self.assertFalse(out.exists())
                return result.stderr.decode()
            report = (out/"preview.json").read_bytes()
            self.assertNotIn(b"CANARY", report)
            source = json.loads(report)["sources"]["orders"]
            self.assertEqual(source["sha256"], hashlib.sha256(data).hexdigest())
            return json.loads(report)

    def test_french(self):
        cfg = settings()
        cfg["orders"]["encoding"] = "cp1252"
        data = "Commande;État;Montant;Devise;Note\n0001;Livré;200,10;MAD;CANARY".encode("cp1252")
        report = self.invoke(data, cfg, 0)
        self.assertEqual(report["sources"]["orders"]["ignored_extra_columns"], 1)
        self.assertEqual(report["preview_ledger"][0]["order_id"], "0001")
        self.assertFalse(report["review"]["review_required"])

    def test_arabic(self):
        cfg = settings()
        cfg["orders"].update(encoding="cp1256", columns=dict(order_id="طلب", status="حالة",
                                                             amount="قيمة", currency="عملة"))
        cfg["statuses"] = {"وصل":"delivered"}
        data = "طلب;حالة;قيمة;عملة\n0001;وصل;200,10;MAD\n".encode("cp1256")
        self.assertEqual(self.invoke(data, cfg, 0)["preview_audit"]["totals"]["delivered"], "200.10")
        bad = self.invoke(data+b"0001;CANARY;1;MAD", cfg, 2)
        self.assertFalse(bad["review"]["inputs_complete"])
        self.assertEqual(bad["sources"]["orders"]["rejected_rows"], 2)

    def test_headers(self):
        for line, reason in [("CANARY;CANARY", "duplicate"), ("A;B;CANARY", "missing"),
                             ("CANARY;;B", "malformed"), ('"CANARY', "malformed"),
                             ("A,B,CANARY", "delimiter")]:
            self.assertIn(reason, self.invoke(line.encode(), settings()))

    def test_declarations(self):
        for key in ("encoding", "decimal", "delimiter"):
            cfg = settings()
            cfg["orders"][key] = "CANARY"
            self.assertIn("unsupported "+key, self.invoke(b"", cfg))
        self.assertIn("decoding failed", self.invoke(b"\xffCANARY", settings()))


def book(rows, change=None):
    output = io.BytesIO()
    wb = openpyxl.Workbook()
    sheet = wb.active
    sheet.title = "Detail"
    for row in rows:
        sheet.append(row)
    if change:
        change(sheet)
    wb.save(output)
    return output.getvalue()


ROWS = [["Commande", "État", "Montant", "Devise", "Note"],
        ["0001", "Livré", 200.10, "MAD", "CANARY"]]


def custom(raw):
    return dict(mode="mapped", currency="MAD", confirmed=True, files={
        "orders": upload(raw, "xlsx", "Detail"),
        "remittances": upload((ROOT/"export-payments.tsv").read_bytes()),
        "config": upload((ROOT/"mapping.json").read_bytes(), "json")})


def netfiles():
    root = ROOT/"net-import"
    cfg = json.loads((root/"mapping.json").read_bytes())
    for name, spec in cfg.items():
        rows = list(csv.reader(io.StringIO((root/(name+".csv")).read_text(encoding="utf-8-sig")),
                               delimiter=spec["delimiter"]))
        col = rows[0].index(spec["columns"]["amount"])
        for row in rows[1:]:
            row[col] = int(row[col].replace(",", ".").split(".")[0])
        yield name, book(rows)


@unittest.skipUnless(openpyxl, "Excel optional")
class Excel(LocalServer):
    def test_custom(self):
        raw = book(ROWS)
        reports = self.request(custom(raw))["reports"]
        self.assertNotIn("CANARY", str(reports))
        meta = json.loads(reports["sources.json"])["orders"]
        self.assertEqual(meta["source_sha256"], hashlib.sha256(raw).hexdigest())
        preview = json.loads(reports["preview.json"])
        self.assertEqual(preview["sources"]["orders"]["sha256"], meta["converted_csv_sha256"])
        self.assertEqual(preview["sources"]["orders"]["records"][0]["source_end_line"], 2)
        self.assertEqual(preview["preview_ledger"][0]["order_id"], "0001")

    def test_unsafe(self):
        for change in (lambda s:s.__setitem__("A2", 1), lambda s:s.__setitem__("C2", 1.234),
                       lambda s:s.__setitem__("E2", "=1"), lambda s:setattr(s["C2"], "number_format", "0"),
                       lambda s:setattr(s.column_dimensions["E"], "hidden", True),
                       lambda s:setattr(s["E2"], "hyperlink", "https://example.invalid"),
                       lambda s:s.__setitem__("C1", "Commande")):
            self.assertNotIn("CANARY", str(self.request(custom(book(ROWS, change)), status=400)))

    def test_net_stale_binding(self):
        files = {name: upload(raw,"xlsx","Detail") for name, raw in netfiles()}
        files["config"] = upload((ROOT/"net-import/mapping.json").read_bytes(), "json")
        data = dict(mode="import", files=files, confirmed=True, deductions=True,
                    currency="MAD", coverage="complete", period="2026-01")
        data["confirm"] = json.loads(self.request(data)["reports"]["import.json"])["confirmation"]
        report = json.loads(self.request(data)["reports"]["settlement.json"])
        self.assertEqual(report["compared_totals"]["outstanding"], "30.00")
        self.assertTrue(report["review"]["inputs_complete"])
        self.assertTrue(report["review"]["monetary_discrepancy"])
        files["orders"] = upload(book([["Store ref","Fulfilment","Value","CCY","Month","Note"],
                                      ["0001","Handed over",300,"MAD","2026-01","CANARY"],
                                      ["0002","Declined",150,"MAD","2026-01","Synthetic"]]),"xlsx","Detail")
        reports = self.request(data)["reports"]
        self.assertIn("expired", reports["import.json"])
        self.assertNotIn("CANARY", str(reports))
        self.assertNotIn("settlement.json",reports)


class Review(LocalServer):
    def test_gross(self):
        data = gross()
        data["files"]["remittances"] = upload(b"event_id,order_id,amount,currency\nA,0001,201,MAD\n")
        r = json.loads(self.request(data)["reports"]["audit.json"])
        self.assertEqual(r["status"], "provisional")
        self.assertEqual(r["review"],dict(inputs_complete=True, monetary_discrepancy=True,review_required=True))

    def test_net(self):
        files = {k:upload((ROOT/"settlement"/(k+".csv")).read_bytes()) for k in ("orders","lines","payouts")}
        files["payouts"] = upload(b"payout_id,batch_id,period,amount,currency\nP,B01,2026-01,231,MAD\n")
        for coverage in ("complete","incomplete"):
            data = dict(mode="net", files=files, confirmed=True, deductions=True, currency="MAD",
                        coverage=coverage, period="2026-01")
            r = json.loads(self.request(data)["reports"]["settlement.json"])
            self.assertEqual(r["status"],"provisional")
            self.assertEqual(r["review"]["inputs_complete"],coverage=="complete")
            self.assertTrue(r["review"]["review_required"])
            if coverage == "complete":
                self.assertEqual(r["compared_totals"]["overpayment"],"1.00")

    def test_canonical_diagnostics(self):
        for header, category in [(b"id,id", "duplicate"), (b"order_id,,amount,currency", "malformed"),
                                 (b"status,order_id,amount,currency", "incorrect header order"),
                                 (b"order_id,status,amount,currency,CANARY", "Extra")]:
            data = gross()
            data["files"]["orders"] = upload(header+b"\n")
            error = self.request(data, status=400)["error"]
            self.assertIn(category, error)
            self.assertNotIn("CANARY", error)

    def test_unavailable_comparison(self):
        files = {k:upload((ROOT/"settlement"/(k+".csv")).read_bytes()) for k in ("orders","lines","payouts")}
        data = dict(mode="net",files=files,confirmed=True,deductions=True,currency="MAD",
                    coverage="incomplete",period="2026-01")
        report = json.loads(self.request(data)["reports"]["settlement.json"])
        self.assertEqual(report["review"], dict(inputs_complete=False, monetary_discrepancy=None,
                                               review_required=True))
