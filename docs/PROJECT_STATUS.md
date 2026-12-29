# Engineering validation

- Reviewed private source: 6e85b42a0ad2ccc1ff92c586bd56ba9d86db2ce5.
- All 151 tests (including 140 prior regressions) and 13 additional independent synthetic checks passed; all 73 source archive members matched their hashes.
- Supported local pathways: explicit gross CSV with UTF-8, CP1252 or CP1256; custom values-only XLSX with JSON mapping; net gross-to-net settlement and separate completeness/difference indicators.
- Development Chromium checks exercised the three language settings, local launcher, localized CSV, Excel, stale confirmation, privacy and mobile width. Independent reviewer additionally checked UI logic and static launchers. Windows/macOS execution and real merchant compatibility remain unverified.
- No real customer data, bank-payment verification, general PDF support or native installer.
- See [reproducible checks](REVIEW.md) and [historical public releases](https://github.com/Anouargh/csv-audit-cleaner/releases).

## v1.1 Beta validation

- Exact reviewed executable candidate: `3c4697528a05e0e160686fb3fbe3b9b933853127`. All 78 original candidate archive members matched SHA-256.
- 164/164 tests passed in both implementation and independent review with no skips; the coordinator reran the same suite successfully. Five additional independent adverse test groups passed.
- Synthetic browser evidence from the implementation: English CSV, French XLSX, Arabic UTF-16 tab export at mobile width. Independent HTTP tests and screenshots passed; independent graphical browser unavailable.
- No actual carrier exports or bank records verified; Windows/macOS execution and hosted CI for this candidate not yet tested. Python 3.10+ is required.
