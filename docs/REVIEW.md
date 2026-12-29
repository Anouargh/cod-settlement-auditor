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
