"""CLI, authenticated preview and exact confirmation of synthetic sources."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_ui import LocalServer, upload, openpyxl
from test_launch import book

sys.path.insert(0, str(Path("scripts").resolve()))
import map_cod
import import_net

EXAMPLE = Path("examples/usd-gross")


def config():
    return dict(currency="USD", basis="gross_cod_principal",
                statuses={"Received": "delivered", "Declined": "refused"},
                orders=dict(encoding="utf-8-sig", delimiter=";", decimal=",", grouping=" ",
                            columns=dict(order_id="Order number", status="Delivery",
                                         amount="Order value", currency="Currency"), ignore=["Note"]),
                remittances=dict(encoding="utf-8-sig", delimiter=",", decimal=".", grouping="none",
                                 columns=dict(event_id="Transfer", order_id="Order number",
                                              amount="Amount", currency="Currency"), ignore=[]))


class Conventions(unittest.TestCase):
    def test_spaces(self):
        for parse in (map_cod.money, import_net.money):
            for group in (" ", "\xa0", "\u202f"):
                spec = dict(decimal=",", grouping=group)
                self.assertEqual(parse(group.join(["12", "345", "678,91"]), spec), 1234567891)
                self.assertEqual(parse("0,01", spec), 1)
                for value in ("01 234,56", "1 23,56", "1 234", "1 234,5", "1 234,567",
                              "1  234,56", " 123,45", "-1,00", "1e4", "1.23", "1 234.56"):
                    with self.assertRaises(ValueError):
                        parse(value.replace(" ", group), spec)
                for other in ({" ", "\xa0", "\u202f"} - {group}):
                    with self.assertRaises(ValueError):
                        parse(f"1{group}234{other}567,89", spec)

    def test_invalid_group_config(self):
        for group in (",", "auto", "\t", ""):
            cfg = config()
            cfg["orders"]["grouping"] = group
            with self.assertRaises(ValueError):
                map_cod.validate(cfg)

    def test_bom(self):
        for raw, codec in [(b"\xff\xfeA","utf-16"), (b"x\x00","utf-16"),
                           (b"\xff\xfe\x00\xd8","utf-16"), ("x".encode("utf-16"),"cp1256"),
                           ("x".encode("utf-8-sig"),"utf-16"), ("x".encode("utf-32"),"utf-16"),
                           (b"x\x00y\x00","utf-8-sig"), (b"\xfe\xff\x00x","cp1252")]:
            with self.assertRaises(map_cod.MappingError):
                map_cod.decode_csv(raw, codec)

    def test_gross_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cfg = config()
            cfg["orders"].update(encoding="utf-16", delimiter="\t", grouping="\u202f")
            cfg["orders"]["columns"]["order_id"] = "طلب"
            raw = 'طلب\tDelivery\tOrder value\tCurrency\tNote\n00041\tReceived\t1\u202f234,56\tUSD\t"CANARY\nX"\n'
            (root/"orders").write_bytes(b"\xfe\xff"+raw.encode("utf-16-be"))
            (root/"cfg").write_text(json.dumps(cfg))
            (root/"pay").write_bytes(b"Transfer,Order number,Amount,Currency\n001,00041,1204.56,USD\n")
            args = [sys.executable, "scripts/map_cod.py", "--orders", root/"orders",
                    "--remittances",root/"pay","--config",root/"cfg","--out-dir",root/"out"]
            subprocess.run(args,check=True,capture_output=True)
            report = json.loads((root/"out/preview.json").read_bytes())
            self.assertNotIn("CANARY",str(report))
            self.assertEqual(report["sources"]["orders"]["records"][0]["source_end_line"],3)
            self.assertEqual(report["preview_audit"]["totals"]["outstanding"],"30.00")
            self.assertIn("001,00041", (root/"out/remittances.csv").read_text())


class GrossEditor(LocalServer):
    def setUp(self):
        self.cfg = config()
        self.orders = (EXAMPLE/"orders.csv").read_bytes().replace(b"Synthetic", b"CANARY")
        self.pay = (EXAMPLE/"payments.csv").read_bytes()

    def send(self, token=None, code=200, orders=None, confirmed=True):
        files = dict(orders=orders or upload(self.orders),remittances=upload(self.pay),
                     config=upload(json.dumps(self.cfg).encode(),"json"))
        result = self.request(dict(mode="grossWizard",files=files,currency="USD",confirmed=confirmed,
                                   confirm=token),status=code)
        self.assertNotIn("CANARY", str(result))
        if code == 200:
            reports = result["reports"]
            if result["report"] == "gross-preview.json":
                self.assertEqual(set(reports),{"gross-preview.json","sources.json"})
                self.assertNotIn("totals",str(result))
            return json.loads(reports[result["report"]])
        return result

    def test_confirm(self):
        preview = self.send(confirmed=False)
        self.assertEqual(preview["sources"]["orders"]["rows"][0]["id"],"00041")
        self.assertEqual(preview["sources"]["orders"]["ignored"],1)
        token = preview["confirmation"]
        self.send(token,400,confirmed=False)
        report = self.send(token)
        self.assertEqual(report["preview_audit"]["totals"]["outstanding"],"30.00")
        self.assertEqual(report["sources"]["orders"]["sha256"],hashlib.sha256(self.orders).hexdigest())
        self.assertNotIn("Note", str(report))

    def test_stale(self):
        token = self.send()["confirmation"]
        self.orders += b"\n"
        self.send(token,400)
        self.orders = self.orders[:-1]
        self.cfg["statuses"]["Other"] = "cancelled"
        self.send(token,400)

    def test_bad_twins(self):
        for status, amount in [("Unknown","1,00"),("Received","5,00"),("Received","12 34,56")]:
            before=self.orders
            self.orders+=f"00041;{status};{amount};USD;CANARY\n".encode()
            r=self.send()
            self.assertEqual(r["status"],"blocked")
            self.assertEqual(r["sources"]["orders"]["rejected"],2)
            self.assertNotIn("confirmation",r)
            self.orders=before

    def test_rejected_multiline_locator(self):
        self.orders = self.orders.replace(b"CANARY", b'"CANARY\nsecond"')
        self.orders += b"00041;Unknown;0,00;USD;CANARY\n"
        result = self.send()
        self.assertEqual(result["sources"]["orders"]["rejected_references"],
                         [{"preview_line":2,"source_end_line":3},{"preview_line":5,"source_end_line":6}])
        self.assertEqual(result["issues"][0]["source_end_line"], 6)
        self.assertNotIn("confirmation", result)

    def test_equivalent(self):
        self.pay+=b"T-001,00041,1204.56,USD\n"
        preview=self.send()
        self.assertEqual(preview["issues"][0]["code"], "duplicate_equivalent")
        self.assertEqual(self.send(preview["confirmation"])["preview_audit"]["totals"]["remitted"],"1290.00")

    def test_extension_checks(self):
        self.cfg["orders"]["ignore"]=[]
        self.assertIn("extra",self.send(code=400)["error"])
        for header, reason in [(b"a;b;c","Missing"),(b"a;b;c;c","Duplicate"),(b"a,b,c,d","delimiter")]:
            item=upload(header)|dict(gross=True,encoding="utf-8-sig",delimiter=";")
            self.assertIn(reason,self.request(item,"/inspect",400)["error"])
        self.request(item,"/inspect",403,self.headers|{"Origin":"null"})

    def test_unicode_readiness(self):
        for delimiter, sep in [("semicolon",";"),("tab","\t")]:
            raw=sep.join(("طلب","Prix","État","Note")).encode("utf-16")
            item=upload(raw)|dict(encoding="utf-16",delimiter=delimiter)
            self.assertEqual(self.request(item,"/readiness")["sha256"],hashlib.sha256(raw).hexdigest())
            item.update(gross=True,delimiter=sep)
            self.assertEqual(self.request(item,"/inspect")["headers"][0],"طلب")
            item.update(encoding="utf-8-sig")
            self.assertIn("BOM",self.request(item,"/inspect",400)["error"])

    def test_net_unicode(self):
        root=Path("fixtures/net-import")
        cfg=json.loads((root/"mapping.json").read_bytes())
        files={}
        for role,spec in cfg.items():
            raw=(root/(role+".csv")).read_text(encoding="utf-8-sig")
            raw=raw.replace("300,00","1\xa0300,00").replace("300.00","1\xa0300.00")
            spec.update(encoding="utf-16",grouping="\xa0")
            files[role]=upload(raw.encode("utf-16"))
        files["config"]=upload(json.dumps(cfg).encode(),"json")
        data=dict(mode="import",files=files,confirmed=True,currency="MAD",period="2026-01",
                  coverage="complete",deductions=True)
        data["confirm"]=json.loads(self.request(data)["reports"]["import.json"])["confirmation"]
        report=json.loads(self.request(data)["reports"]["settlement.json"])
        self.assertEqual(report["compared_totals"]["expected_net"],"1230.00")
        cfg["orders"]["encoding"]="cp1252"
        files["config"]=upload(json.dumps(cfg).encode(),"json")
        rejected=self.request(data)["reports"]
        self.assertNotIn("settlement.json",rejected)
        self.assertIn("BOM",rejected["import.json"])

    @unittest.skipUnless(openpyxl, "Optional Excel reader")
    def test_sheet(self):
        self.cfg["orders"].update(delimiter=",",grouping="\xa0")
        rows=[["Order number","Delivery","Order value","Currency","Note"],
              ["00041","Received","1\xa0234,56","USD","CANARY"],
              ["00042","Received",85.44,"USD","CANARY"]]
        item=upload(book(rows),"xlsx","Detail")
        inspect=item|dict(encoding="utf-8-sig",delimiter=",",gross=True)
        self.assertEqual(self.request(inspect,"/inspect")["headers"],rows[0])
        self.assertEqual(self.request(inspect|{"categories":{"status":1}},"/inspect"),
                         {"values":{"status":["Received"]}})
        token=self.send(orders=item)["confirmation"]
        self.assertEqual(self.send(token,orders=item)["preview_audit"]["totals"]["outstanding"],"30.00")
        self.send(orders=upload(book(rows,lambda s:s.__setitem__("A2",41)),"xlsx","Detail"),code=400)
        for fn in (lambda s:s.__setitem__("E2","=1"),lambda s:setattr(s.column_dimensions["B"],"hidden",True)):
            self.request(inspect|upload(book(rows,fn),"xlsx","Detail"),"/inspect",400)
