# Engineering validation

- Reviewed private source: 6e85b42a0ad2ccc1ff92c586bd56ba9d86db2ce5.
- All 151 tests (including 140 prior regressions) and 13 additional independent synthetic checks passed; all 73 source archive members matched their hashes.
- Supported local pathways: explicit gross CSV with UTF-8, CP1252 or CP1256; custom values-only XLSX with JSON mapping; net gross-to-net settlement and separate completeness/difference indicators.
- Development Chromium checks exercised the three language settings, local launcher, localized CSV, Excel, stale confirmation, privacy and mobile width. Independent reviewer additionally checked UI logic and static launchers. Windows/macOS execution and real merchant compatibility remain unverified.
- No real customer data, bank-payment verification, general PDF support or native installer.
- See [reproducible checks](REVIEW.md) and [historical public releases](https://github.com/Anouargh/csv-audit-cleaner/releases).
