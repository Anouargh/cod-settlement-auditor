# First audit in COD Settlement Auditor

**Start with the two fictional files below.** You need Python 3.10 or newer on your computer. This source package has no installer or bundled runtime. CSV needs no extra package. Nothing is uploaded to an external server.

1. Extract the entire ZIP. On Windows double-click **Start.cmd**. On macOS or Linux open a terminal in the extracted folder and run `sh Start.command`. If necessary run `py -3 scripts/local_ui.py` on Windows or `python3 scripts/local_ui.py` elsewhere.
2. Keep the terminal open. If the browser does not open, copy the full address printed there into a browser on the same computer. Keep the link private. Choose your language before choosing files.
3. Choose **Gross · map orders and payments visually**. This workflow requires remittances **before** fees. For payouts after deductions use the [three-file net workflow](references/net-import.md).
4. Under Orders choose [orders.csv](examples/usd-gross/orders.csv). Under Gross remittances choose [payments.csv](examples/usd-gross/payments.csv). In each matching tab choose the settings below and click **Read column names**.

| File | Encoding | Delimiter | Decimal | Grouping |
| --- | --- | --- | --- | --- |
| Orders | UTF-8 / BOM | Semicolon | Comma | Space |
| Gross remittances | UTF-8 / BOM | Comma | Dot | None |

5. In **Orders**, assign Order number → Order ID, Delivery → Status, Order value → Amount, Currency → Currency, Note → Ignore. Choose **Read selected labels**. Assign Declined → Refused and Received → Delivered. Verify meanings yourself on other files. A status column selected in error can reveal personal labels on your screen.
6. In **Gross remittances**, assign Transfer → Event ID, Order number → Order ID, Amount → Amount and Currency → Currency. A payment reference identifies one movement. An order may have several movements. Never assign the same field twice or ignore payment information.
7. Enter **USD** and click **Preview import**. Check order 00041 against the original. Its value is 1,234.56 and its payment is 1,204.56. Inspect the counts, ignored columns and references. The screen shows up to ten accepted rows per file. Download gross-preview.json to check all mapped rows. Resolve any blocked rows first.
8. Confirm the currency, period and gross basis only after checking them. Click **Confirm and audit gross payments**. Expect **$1,320 delivered, $1,290 remitted and $30 outstanding**. A refused order worth $45 is separate. The discrepancy requires investigation and does not prove a loss or bank transfer.
9. Save preview.json and sources.json together in a private folder. Use **Save private mapping JSON** only if you want to store source headings and status labels. Reuse through **Gross · CSV / XLSX with mapping JSON**. Recheck every declaration. Treat spreadsheet IDs as text. Close the tab and press Ctrl+C in the terminal when done.

## When your own files differ

- Excel Unicode Text (.txt or .tsv) commonly uses tabs. Select **UTF-16 with BOM** only if the export specifies it. A missing byte order mark requires a fresh export. For legacy text choose the documented encoding of each source.
- For 1 234,56 choose decimal comma and the exact space used. Ordinary, non-breaking and narrow non-breaking spaces are separate choices. Grouped amounts require groups of three digits and exactly two decimal places. Never replace separators by guessing.
- For gross [plain Excel workbooks](README.md#optional-excel-input) choose a visible sheet in the visual editor. Encoding and delimiter apply only to text exports. Select decimal and grouping for text amounts. Net custom XLSX still requires a JSON mapping.
- If only one source exists, use **Check one CSV** to request additional evidence. A matching header does not verify a provider. Real carrier compatibility remains **UNVERIFIED**.
