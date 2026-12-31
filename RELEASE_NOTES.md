# v1.1.0-beta Windows x64 portable preview

- Bundled Python runtime, local browser UI and workers; no separate Python installation intended. Extract the entire portable folder. Unsigned beta, not a native installer.
- Native Windows x64 CI: 167 tests passed, one POSIX-only skip; packaged smoke with restricted application PATH passed. Owner's Windows PC opened the app and reproduced the synthetic net example ($230 expected, $200 reported paid, $30 outstanding); Python was installed.
- Public ZIP re-packaged from the verified private artifact: only START-HERE.txt updated for public use; all other 97 archive entries byte-identical, including executable and runtime. No rebuild.
- Corrected source-test UTF-8 fixture; version/schema distinction, duplicate mapped-row vs distinct IDs, explicit launcher message when Python missing, and authenticated server stop.
- Fresh consumer PC without Python, SmartScreen acceptance, macOS, carrier compatibility and actual payment verification remain UNVERIFIED. The examples are synthetic. See [Windows checks](docs/WINDOWS.md).

---

# v1.1.0-beta · Gross visual mapping

- Visually map orders and gross remittances from CSV/TSV, BOM-marked UTF-16 text, and supported values-only Excel files without handwriting JSON. Review mapped rows and confirm exact input files before comparing.
- Strict explicit ordinary/nonbreaking/narrow nonbreaking space grouping, decimal settings and UTF-16 BOM diagnostics.
- Named downloadable source package and [USD quick-start](QUICKSTART.md); Python 3.10+ required.
- 164/164 synthetic tests and five additional independent adverse groups passed. Windows/macOS execution, real carrier compatibility and bank-payment verification remain unverified.

---

# v1.0.0-beta · COD Settlement Auditor

The first release under the new name consolidates the earlier CSV Audit Cleaner beta work. It adds explicit Windows CSV encodings, values-only custom Excel imports using reviewed JSON mappings, independent evidence/completeness and monetary-difference flags, a trilingual local interface and local launchers.

151 regression and 13 additional independent synthetic checks passed locally. Windows/macOS launch and genuine carrier formats remain unverified; no funds or banking activity are verified. The PDF arithmetic feature is experimental and supports three exact text layouts only. No native binary or installer is included.

[Start here](README.md) · [Provenance and previous project](docs/PROVENANCE.md).

---

# v0.6.0-beta · Release notes

**Check a PDF invoice** locally for three narrowly defined text layouts: two explicit pipe layouts and one fixed six-column positioned table. The optional pinned pypdf parser checks printed gross, delivery fees and expected net using exact minor units. It supports repeated headings and footers across pages and gives scoped page/line findings; incomplete inputs suppress amounts.

- [Try the synthetic two-page example](references/invoice.md). EUR 256.00 collected less EUR 13.01 fees leaves EUR 242.99 expected. A match checks document arithmetic only.
- No OCR, general PDF table recognition, unsupported adjustments, or independent payout verification. No actual merchant records are included. Carrier compatibility remains **UNVERIFIED**.
- 140 independent synthetic tests passed; source documents remain private and local.

# v0.5.0-beta · Release notes

**Check one CSV** in the local browser or run `scripts/readiness.py` to see what evidence is still needed. The downloadable checklist includes a file hash, structural findings and flagged physical lines. It omits raw headers and cell values. A single file never produces a settlement.

- [Try the synthetic waybill example](references/readiness.md). Keep delivery and payment states separate, and request itemized deductions and an independent payout statement.
- The original public ALMA educational worksheet was checked privately and is excluded from the package. Its allocated receipt does not prove bank payment.
- A separate three-ledger simulation shows PKR 3,600 expected and 3,450 reported, leaving 150 unexplained. No adjustment is assumed.

Actual merchant formats and carrier compatibility remain **UNVERIFIED**. No bank receipt was verified.

# v0.4.0-beta · Release notes

Map three CSV exports in a local browser without writing JSON. Choose the order, courier detail and payout columns, define statuses and transaction types, then review the normalized records before exporting. Save a private mapping to reuse with the existing JSON workflow.

- Choose one movement per row or one shipment per row with explicit collection, eligible fee and courier-paid refund amounts.
- Missing evidence, unknown labels and repeated references block the import. Resolve exceptions before confirming.
- Keep the mapping private. It contains source headers and category labels.

[Try the synthetic walkthrough](references/net-import.md). One month and one two-decimal currency per review. Custom mapping accepts CSV or TSV. Excel requires canonical inputs. Carrier compatibility remains unverified and the tool cannot confirm bank receipt.

# v0.3.0-beta · Release notes

Review gross remittances by order or compare net courier settlements by batch in a local browser. The interface accepts CSV and selected worksheets from plain XLSX files, shows provisional results and exports reports with source references.

- Compare one month of canonical orders, collections, eligible fees, courier-paid refunds and payouts. Outstanding balances and overpayments stay separate by batch.
- Select visible worksheets explicitly. Changing sheets clears previous results and confirmations. Excel requires optional openpyxl 3.1.5.
- CSV reports record ignored trailing empty rows. Gross audit directories request owner-only permissions on POSIX.

[Try the synthetic example](README.md). Evidence is limited to synthetic records. The tool cannot verify bank receipts or the completeness of supplied ledgers.
