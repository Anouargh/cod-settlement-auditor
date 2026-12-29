# COD Settlement Auditor v1.0 Beta

**v1.0.0-beta · First release under the new name** · Python 3.10+ · [MIT](LICENSE)

Compare cash-on-delivery orders with courier collections, fees, refunds and reported payouts on your computer. See which batches have money outstanding, which have excess payments and where records are missing. No account, hosted service or telemetry.

## Example: find an outstanding $30.00

The following **synthetic USD settlement** is reproducible with the sample files below. Collections of $300.00 less $30.00 in eligible fees and $40.00 in courier-paid refunds give $230.00 expected. The payout record reports $200.00, leaving **$30.00 outstanding** for review. The separate $150.00 refused order is not a financial loss estimate.

![Synthetic USD example: $230.00 expected, $200.00 reported paid, $30.00 outstanding](docs/assets/settlement-usd.svg)

## Open the local interface

Extract the source ZIP on a trusted computer with Python installed. Launch from the extracted folder.

| System | Start | Terminal fallback |
| --- | --- | --- |
| Windows | Double-click `Start.cmd` | `py -3 scripts/local_ui.py` |
| macOS | Open `Start.command` if executable and permitted | `sh Start.command` |
| Linux | Run `./Start.command` if executable | `sh Start.command` |

The launchers ask your default browser to open the private loopback address. If necessary copy the entire printed address including the part after # into a browser on the same device. Keep the terminal open. Never forward the port or share the link. Refreshing clears access. Close the tab and press Ctrl+C in the terminal when finished. Nothing installs automatically.

Try the local interface in English, French or Arabic. Choose **Try a net example** for the built-in synthetic illustration, or choose **Net · settlement by batch** and load the three USD example files below. The built-in example uses its own test currency. Example and language changes reset file selections.

**USD sample files:** [Orders](docs/examples/usd-net/orders.csv) · [Collections and deductions](docs/examples/usd-net/lines.csv) · [Reported payouts](docs/examples/usd-net/payouts.csv). Select currency `USD`, month `2026-01`, complete evidence coverage and the two relevant declarations. These files are fictional and contain no customer details. If using the original release ZIP, download these three documentation samples separately from the current repository.

## Choose the evidence you have

- **One file** · [Check one CSV](references/readiness.md) lists missing evidence. A single export cannot establish a settlement.
- **Gross** · Compare orders with gross remittances before fees using the [canonical CSV contract](references/input-contract.md) or an explicit [gross mapping](fixtures/mapping.json).
- **Net** · Use independent orders, courier detail and payouts. [Map three CSVs visually](references/net-import.md) or use a JSON mapping. Confirm statuses, payment meanings, month, currency, coverage and eligible deductions. Verify the preview before confirmation.
- **Experimental PDF arithmetic** · [Three exact text layouts](references/invoice.md) only. Optional pypdf 6.21.4. No OCR, general PDF import or settlement from an invoice.

Use one two-decimal currency per run. Net comparison covers one month and requires full collections on delivered orders. No currency conversion, inferred tariffs, cross-batch offsets or bank verification. **Carrier and real merchant export compatibility remain UNVERIFIED.** The examples are synthetic. See the [original CSV Audit Cleaner releases](https://github.com/Anouargh/csv-audit-cleaner/releases) for development history and the [anonymized merchant test request](https://github.com/Anouargh/csv-audit-cleaner/issues/5).

## Optional Excel input

CSV uses the standard library. For plain .xlsx, choose to install `openpyxl==3.1.5` in a trusted Python environment with `python -m pip install openpyxl==3.1.5` from PyPI or an approved local wheel. Start the interface with that same interpreter using `python scripts/local_ui.py --open`.

1. Choose canonical inputs for exact standard headers. For custom exports choose **Gross · CSV / XLSX with mapping JSON** or **Net · CSV / XLSX with mapping JSON**. Start from the [gross](fixtures/mapping.json) or [net](fixtures/net-import/mapping.json) example and confirm exact column and status names. The visual mapping editor itself accepts CSV/TSV only.
2. Select a visible worksheet for each workbook. Use a single rectangular table starting at A1, unique text headers in row 1, contiguous cells and rows, one physical row per record. IDs, month and labels must be text. Numeric money must have at most two decimals and a supported plain format. Do not convert previously rounded IDs to text. Request the original IDs.
3. In each XLSX mapping use `utf-8-sig` for the temporary CSV. Select its delimiter and the decimal convention for text amounts. Numeric money uses the underlying decimal token. Gross counts unused columns. Net requires an exact ignore list. Ignored worksheet values are removed before staging. Never ignore potential financial evidence.
4. Check the preview. Save `sources.json` alongside the reports. It identifies original workbook SHA-256, sheet and converted CSV SHA-256. CSV line N corresponds to worksheet row N. Map canonical lines back through the import report. A changed workbook requires a fresh confirmation.

Limits include 2 MiB per browser input, 64 ZIP parts, 8 MiB expanded, 26 columns, 5,000 data rows, 1,024 characters per mapped cell, 2 MiB converted CSV and 16 MiB generated reports. No macros, formulas, links, merged cells, hidden table columns or hidden rows. Formatting, sparse data or other workbook features may prevent import. Obtain a reviewed values-only export if blocked.

## Reading results

In audit and settlement JSON, `review` adds three fields. Gross previews also expose them under `preview_audit`. A validated net import preview includes them before confirmation.

| Field | Meaning |
| --- | --- |
| `inputs_complete` | No blocking input or declared coverage gaps under the selected contract. This cannot prove that the source includes every real transaction. |
| `monetary_discrepancy` | Outstanding or excess money on comparable records. Null if no net batch can be compared. A discrepancy can coexist with incomplete evidence. |
| `review_required` | An input gap or a balance difference needs attention. Check issue details and original records. |

Existing status values, gross report schema marker 0.1, arithmetic and CLI exits are preserved. Valid overpayment can have complete inputs and still be provisional with exit 2. A normal unpaid balance can return 0 and require follow-up. Equivalent replay counts once in canonical audits. Never interpret an exit code as proof of payment. On 2 inspect exceptions or CLI usage. On 1 discard partial output and correct the error. A blocked import cannot produce a settlement.

## COD-001 synthetic mapping dry run

Canonical CSV always uses UTF-8 with optional BOM, comma delimiter and exact headers. For gross exports each JSON source may independently specify `"encoding": "cp1252"`, `"cp1256"` or the default `"utf-8-sig"`. Select comma, semicolon or tab and decimal dot or comma explicitly. No encoding or currency guessing. Check all ignored columns and the source end-line references.

```sh
python scripts/map_cod.py --config fixtures/mapping.json --orders fixtures/export-orders.csv --remittances fixtures/export-payments.tsv --out-dir my-new-preview
```

After inspecting a successful preview, run the gross audit on its normalized copies. Replace `CURRENCY` with the exact three-letter code in the mapping configuration (no currency conversion is performed).

```sh
python scripts/audit_cod.py --orders my-new-preview/orders.csv --remittances my-new-preview/remittances.csv --currency CURRENCY --out-dir my-new-report
```

## Compare net courier settlements separately

[Settlement contract](references/settlement-contract.md) · [Custom import guide](references/net-import.md)

```sh
python scripts/settle_cod.py --orders docs/examples/usd-net/orders.csv --lines docs/examples/usd-net/lines.csv --payouts docs/examples/usd-net/payouts.csv --currency USD --period 2026-01 --basis gross-to-net --coverage complete --deductions eligible-fees-and-courier-refunds --out-dir local-reports
```

## Privacy and review

Use fresh private output folders. POSIX requests 0700. Check Windows permissions yourself. Keep originals, mappings, downloads, IDs, hashes and amounts private. The browser sends files only to the local server. Temporary working files are cleaned up after normal processing. Reports, technical details and some diagnostics retain English keys and wording. Browser-native file and date controls follow your system locale.

For local agent use see [SKILL.md](SKILL.md). Verify with `python -m unittest discover -s tests` and check for optional skips. See [review steps](docs/REVIEW.md), [provenance](docs/PROVENANCE.md) and [engineering evidence](docs/PROJECT_STATUS.md). Report problems with synthetic examples only.
