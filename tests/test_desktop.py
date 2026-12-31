from pathlib import Path
import json
import subprocess
import sys
from test_ui import LocalServer, upload
from test_gross_editor import config


class DesktopTests(LocalServer):
    def test_counted(self):
        folder = Path("examples/usd-gross")
        data = (folder/"payments.csv").read_bytes()
        files = dict(orders=upload((folder/"orders.csv").read_bytes()),
                     remittances=upload(data + data.splitlines(keepends=True)[1]),
                     config=upload(json.dumps(config()).encode(),"json"))
        request = dict(mode="grossWizard",currency="USD",files=files)
        preview = json.loads(self.request(request)["reports"]["gross-preview.json"])
        source = preview["sources"]["remittances"]
        self.assertEqual(len(source["rows"]), 3)
        self.assertEqual(source["distinct_ids"], 2)
        request.update(confirm=preview["confirmation"],confirmed=True)
        audit = json.loads(self.request(request)["reports"]["preview.json"])["preview_audit"]
        self.assertEqual(audit["totals"]["outstanding"], "30.00")

    def test_stop_access(self):
        self.request({"stop":True}, "/stop", 403, self.headers | {"X-Session":"wrong"})
        self.request({"stop":True}, "/stop", 403, self.headers | {"Origin":"null"})
        self.request({}, "/stop", 400)
        self.request(path="/")

    def test_windows_launcher(self):
        launch = Path("Start.cmd").read_bytes()
        self.assertNotIn(b"\n",launch.replace(b"\r\n",b""))
        self.assertIn(b"https://www.python.org/downloads/windows/", launch)
        self.assertNotIn(b"pip install",launch)

    def test_dispatch_rejects_unknown_engine(self):
        result = subprocess.run([sys.executable, "scripts/desktop.py", "--engine", "other.py"],
                                timeout=10, capture_output=True)
        self.assertEqual(result.returncode, 2)
