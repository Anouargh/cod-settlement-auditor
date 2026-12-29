# Independent review

Work on an extracted copy using synthetic inputs. Compare the archive hash and verify the per-file manifest using `sha256sum -c` from the extracted root or a local equivalent. Keep the manifest outside the source tree. Archive extraction may discard execute permissions.

1. **Suite** — Run `python -m unittest discover -s tests -v`. Check for skips. Full local coverage used Python 3.12.14, openpyxl 3.1.5, pypdf 6.21.4, ReportLab 4.4.9 and Pillow for synthetic PDF test generation. No optional dependencies are required to run CSV workflows.
2. **Launcher** — From the extracted directory run `sh Start.command` on Linux. Check that the browser opens 127.0.0.1 on a random port. The private URL fragment should disappear after loading. Choose English, Français and العربية in turn. For each, run the built-in example, check 230.00 expected, 200.00 recorded and 30.00 outstanding. Check RTL and narrow screens. Changing language resets selections. Close the browser tab and stop the terminal with Ctrl+C. Restart to verify the old session is invalid. Repeat on Windows and macOS before claiming support.
3. **Legacy CSV** — Run the [gross example](../README.md#cod-001-synthetic-mapping-dry-run) unchanged. Repeat with a copy of the French orders file explicitly encoded in cp1252 and the matching JSON declaration. Verify missing/extra, repeated and malformed headers. Check the cp1256 duplicate quarantine test in [test_launch.py](../tests/test_launch.py).
4. **Custom Excel** — To generate synthetic workbooks locally, run the following from the project root in a fresh copy with openpyxl installed.

```sh
python -c "import sys,pathlib; sys.path.insert(0,'tests'); import test_launch as t; d=pathlib.Path('private-data'); d.mkdir(mode=448); (d/'gross.xlsx').write_bytes(t.book(t.ROWS)); [(d/(k+'.xlsx')).write_bytes(v) for k,v in t.netfiles()]"
```

For gross mapping choose gross.xlsx, fixtures/export-payments.tsv and fixtures/mapping.json. Select Detail. Verify 0001 and 200.10. For net JSON mapping choose orders.xlsx, lines.xlsx and payouts.xlsx with fixtures/net-import/mapping.json. Select Detail for each workbook and confirm the synthetic January 2026 MAD declarations. Check the separate SHA-256 values in sources.json. Verify that changing the worksheet invalidates the result and that ignored values never appear. Try a numeric ID, a formula or hidden column and expect a refusal.

5. **Independent flags** — In a copy of fixtures/settlement/payouts.csv change 200.00 to 231.00. Check the canonical net report for 1.00 excess, complete inputs, a monetary discrepancy and exit 2. Mark coverage incomplete and verify missing evidence blocks comparison. No calculated amount proves payment.
6. **Privacy** — Use only synthetic files. Confirm that the local UI has no remote asset requests. Inspect reports before sharing. No named carrier format has been verified.

## COD-010 review checklist

- Verify the exact named release ZIP against the SHA-256 in its companion manifest, extract into a new private directory and run `sha256sum -c ../COD-Settlement-Auditor-v1.1.0-beta.manifest.txt` there, with the manifest one level above. The integrated archive preserves published presentation and CI files; its manifest lists the exact archive members. See provenance for the reviewed implementation commit.
- Run `python -m unittest discover -s tests -p test_gross_editor.py` for 13 focused cases. Run the full suite above with optional dependencies. Do not count skips as verified.
- Follow the [English walkthrough](../QUICKSTART.md) on Linux via `sh Start.command`. Expect USD 1,320 delivered and 1,290 remitted. Verify the first preview contains accepted rows and separate rejected references without totals. The confirmation button starts disabled. Re-enter currency or change a mapping and verify the old result disappears. Save the private mapping and check that replaying it with an unexpected column stops.
- Repeat with a visible values-only sheet in French and UTF-16 tab exports in Arabic at 390 px. Workbook sheet changes and encoding changes must invalidate results. Numeric IDs, formulas and hidden columns must stop. Confirm that gross transfers retain the original payment ID separately from the order ID.
- Test missing or wrong BOM, malformed UTF-16, mixed spaces, incomplete groups and extra decimals. Verify that unknown statuses or conflicting repeated IDs block the comparison, that exact repeats count once, and that a multiline ignored value cannot leak or shift a rejected reference.
- Technical errors and JSON keys can remain in English. Windows and macOS, native packaging, hosted CI, bank records and real carrier exports are outside this local verification.

Local evidence on Linux with Python 3.12.14 and Git 2.56.1: 164/164 tests passed (151 preserved and 13 added). Chromium exercised the visual gross editor with English CSV, French XLSX and Arabic BOM-marked UTF-16 tab text at 390 pixels. The synthetic USD result was 1,320.00 delivered, 1,290.00 remitted and 30.00 outstanding.
