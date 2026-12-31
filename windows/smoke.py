"""External verifier. Python and Playwright belong to the tester, not the app."""
import base64
import io
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
from http.client import HTTPConnection
from urllib.parse import urlsplit

import openpyxl
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def upload(raw, kind="csv", **opts):
    return dict(type=kind, data=base64.b64encode(raw).decode(), **opts)


def smoke(executable, work):
    env = {k:v for k,v in os.environ.items()
           if not k.upper().startswith(("PYTHON", "PYI_", "_PYI_", "VIRTUAL_ENV", "BROWSER"))}
    env["PATH"] = str(work)
    assert not any(shutil.which(x, path=str(work)) for x in ("py","python","python3"))
    app = subprocess.Popen([str(executable), "--no-browser"], cwd=work, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        first = queue.Queue()
        threading.Thread(target=lambda:first.put(app.stdout.readline()), daemon=True).start()
        address = first.get(timeout=30).split()[1]
        url = urlsplit(address)
        assert url.hostname == "127.0.0.1" and url.port and len(url.fragment) > 30
        headers = {"Content-Type":"application/json","Origin":"http://"+url.netloc,"X-Session":url.fragment}

        def post(route, data, status=200, override=None):
            conn = HTTPConnection(url.netloc,timeout=35)
            try:
                conn.request("POST",route,json.dumps(data),headers | (override or {}))
                response = conn.getresponse()
                body = response.read()
                assert response.status == status, (route,response.status)
                assert response.getheader("Cache-Control") == "no-store"
                assert b"CANARY" not in body
                return json.loads(body) if body else None
            finally:
                conn.close()

        for bad in ({"Host":"elsewhere"},{"Origin":"null"},{"X-Session":"wrong"}):
            post("/stop",{"stop":True},403,bad)
        example = ROOT/"examples/usd-gross"
        orders = (example/"orders.csv").read_bytes()
        payments = (example/"payments.csv").read_bytes()
        malformed = upload(b"CANARY", encoding="utf-16", delimiter="tab")
        assert "BOM" in post("/readiness",malformed,400)["error"]
        assert post("/readiness",upload(orders, encoding="utf-8-sig", delimiter="semicolon"))["status"]=="needs_evidence"
        net = ROOT/"docs/examples/usd-net"
        files = {p.stem:upload(p.read_bytes()) for p in net.glob("*.csv")}
        data = dict(mode="net",currency="USD",period="2026-01",coverage="complete",
                    confirmed=True,deductions=True,files=files)
        assert json.loads(post("/run",data)["reports"]["settlement.json"])["compared_totals"]["outstanding"]=="30.00"
        mapped = ROOT/"fixtures/net-import"
        data.update(mode="import",currency="MAD")
        data["files"] = {r:upload((mapped/(r+".csv")).read_bytes()) for r in ("orders","lines","payouts")}
        data["files"]["config"]=upload((mapped/"mapping.json").read_bytes(),"json")
        data["confirm"]=json.loads(post("/run",data)["reports"]["import.json"])["confirmation"]
        assert "settlement.json" in post("/run",data)["reports"]
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["order_id","status","amount","currency"])
        ws.append(["00041","delivered",1234.56,"USD"])
        ws.append(["00042","delivered",85.44,"USD"])
        buf = io.BytesIO()
        wb.save(buf)
        book = upload(buf.getvalue(),"xlsx",sheet=ws.title)
        assert post("/sheets",book)["sheets"] == [ws.title]
        canonical = payments.replace(b"Transfer,Order number,Amount,Currency",b"event_id,order_id,amount,currency")
        gross = dict(mode="gross",currency="USD",confirmed=True,files=dict(orders=book,remittances=upload(canonical)))
        assert json.loads(post("/run",gross)["reports"]["audit.json"])["totals"]["outstanding"]=="30.00"
        ws["A2"] = "=1"
        buf = io.BytesIO()
        wb.save(buf)
        post("/sheets",upload(buf.getvalue(),"xlsx"),400)
        pdf = upload((ROOT/"fixtures/invoice/table.pdf").read_bytes(),"pdf",confirmed=True,
                     layout="table",decimal="dot",currency="EUR",period="2031-07")
        assert post("/invoice",pdf)["status"] == "matched"
        print("PASS loopback guards, invalid input, readiness, net, mapped net, gross XLSX and PDF")
        with sync_playwright() as pw:
            options = {"channel":"msedge"} if os.name=="nt" else {"executable_path":"/usr/bin/chromium"}
            browser = pw.chromium.launch(headless=True, **options)
            page = browser.new_page()
            page.set_default_timeout(15000)
            page.goto(address)
            assert "#" not in page.url
            page.select_option("#mode","grossWizard")
            page.set_input_files("#orders",str(example/"orders.csv"))
            page.set_input_files("#remittances",dict(name="payments.csv",mimeType="text/csv",
                                                      buffer=payments+payments.splitlines(keepends=True)[1]))
            for role in ("orders","remittances"):
                order = role == "orders"
                page.click(f"button[data-role={role}]")
                def choose(key,value):
                    page.select_option("#"+role+"-"+key,value)
                choose("encoding","utf-8-sig")
                choose("delimiter",";" if order else ",")
                choose("decimal","," if order else ".")
                choose("grouping"," " if order else "none")
                panel=page.locator(f"section[data-role={role}]")
                panel.locator("button").first.click()
                fields=["order_id","status","amount","currency","ignore"] if order else ["event_id","order_id","amount","currency"]
                for i,key in enumerate(fields):
                    choose(f"field-{i}",key)
                if order:
                    panel.locator("button").nth(1).click()
                    choose("status-0","refused")
                    choose("status-1","delivered")
            page.fill("#currency","USD")
            page.click("#run")
            page.wait_for_selector("#grossBasis")
            assert "Distinct payments 2" in page.inner_text("#result")
            assert "Mapped rows 3" in page.inner_text("#result")
            assert page.is_disabled("#auditGross")
            page.check("#grossBasis")
            page.click("#auditGross")
            with page.expect_download() as event:
                page.click('a[download="preview.json"]')
            report = json.loads(event.value.path().read_bytes())["preview_audit"]
            assert [report["totals"][k] for k in ("delivered","remitted","outstanding")]==["1320.00","1290.00","30.00"]
            page.evaluate("window.scrollTo(0,0)")
            page.screenshot(path=str(ROOT/"windows-smoke.png"),full_page=True)
            page.on("dialog", lambda dialog:dialog.accept())
            page.click("#stop")
            page.wait_for_selector("text=Server stopped.")
            browser.close()
        assert app.wait(timeout=12)==0
        print("PASS visible gross mapping, duplicate, exact USD result and graceful exit")
    finally:
        if app.poll() is None:
            app.kill()
            app.wait(timeout=10)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Smoke checks require assertions.")
    with tempfile.TemporaryDirectory(prefix="COD smoke ") as folder:
        smoke(Path(sys.argv[1]).resolve(strict=True),Path(folder))
