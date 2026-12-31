"""Native builder. Run only in the isolated Windows build environment."""
from importlib.metadata import distribution
from pathlib import Path
import platform
import shutil
import subprocess
import sys

if (sys.platform != "win32" or sys.maxsize <= 2**32 or
        platform.machine().upper() != "AMD64" or sys.version_info[:3] != (3, 12, 10)):
    sys.exit("Requires native x64 Windows and 64-bit CPython 3.12.10.")

name = "CODSettlementAuditor"
target = Path("dist") / name
if target.exists():
    sys.exit("Use a fresh build directory.")
subprocess.run([
    sys.executable, "-m", "PyInstaller", "--clean", "--onedir", "--console",
    "--noupx", "--name", name, "--paths", "scripts", "--add-data", "scripts/ui:ui",
    "--hidden-import", "openpyxl", "--hidden-import", "pypdf",
    "--hidden-import", "encodings.cp1252", "--hidden-import", "encodings.cp1256",
    "--hidden-import", "encodings.utf_16", "--copy-metadata", "pypdf",
    "scripts/desktop.py"
], check=True)
shutil.copy("LICENSE", target)
shutil.copy("windows/START-HERE.txt", target)
notices = target / "Notices"
notices.mkdir()
shutil.copy(Path(sys.base_prefix)/"LICENSE.txt", notices/"Python.txt")
for package in ("openpyxl", "et-xmlfile", "pypdf", "pyinstaller"):
    dist = distribution(package)
    folder = notices / (package + "-" + dist.version)
    folder.mkdir()
    for f in dist.files:
        if f.name.lower().startswith(("licence", "license", "copying", "notice")):
            shutil.copy(dist.locate_file(f), folder)
    if not any(folder.iterdir()):
        sys.exit("Missing license for " + package)
