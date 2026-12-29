"""Dry-run explicit CSV mappings and preview the gross COD audit locally."""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
import tempfile
from pathlib import Path

import audit_cod as audit


class MappingError(ValueError):
    """Only fixed, safe messages may cross the browser boundary."""


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def require_keys(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("expected exactly: " + ", ".join(keys))


def label(value):
    return isinstance(value, str) and value.strip() and value == value.strip() and value.isprintable()


def read_bytes(path):
    with path.open("rb") as stream:
        data = stream.read(audit.MAX_BYTES + 1)
    if len(data) > audit.MAX_BYTES:
        raise ValueError("file exceeds limit")
    return data


def validate(config):
    require_keys(config, ["currency", "basis", "statuses", "orders", "remittances"])
    currency = config["currency"]
    if not isinstance(currency, str) or not re.fullmatch("[A-Z]{3}", currency):
        raise ValueError("expected three uppercase ASCII currency letters")
    if config["basis"] != "gross_cod_principal":
        raise ValueError("explicit gross_cod_principal required")
    statuses = config["statuses"]
    if not isinstance(statuses, dict) or not statuses or any(
        not label(k) or v not in audit.STATUSES for k, v in statuses.items()
    ):
        raise ValueError("expected explicit source statuses mapped to canonical states")
    for name, fields in [("orders", audit.ORDER_FIELDS), ("remittances", audit.PAY_FIELDS)]:
        spec = config[name]
        keys = ["delimiter", "decimal", "columns"]
        if isinstance(spec, dict) and "encoding" in spec:
            keys.append("encoding")
        require_keys(spec, keys)
        if spec.get("encoding", "utf-8-sig") not in ("utf-8-sig", "cp1252", "cp1256"):
            raise MappingError(f"{name}: unsupported encoding. Choose utf-8-sig, cp1252 or cp1256.")
        if spec["delimiter"] not in (",", ";", "\t"):
            raise MappingError(f"{name}: unsupported delimiter. Choose comma, semicolon or tab.")
        if spec["decimal"] not in (".", ","):
            raise MappingError(f"{name}: unsupported decimal. Choose dot or comma.")
        columns = spec["columns"]
        require_keys(columns, fields)
        if not all(map(label, columns.values())) or len(set(columns.values())) != len(fields):
            raise ValueError(f"{name}: expected distinct nonempty column names")


def stage(path, target, spec, fields, statuses):
    data = read_bytes(path)
    role = "orders" if statuses is not None else "remittances"
    encoding = spec.get("encoding", "utf-8-sig")
    try:
        if encoding != "utf-8-sig" and data.startswith(b"\xef\xbb\xbf"):
            raise MappingError(f"{role}: UTF-8 BOM conflicts with selected encoding.")
        reader = csv.reader(io.StringIO(data.decode(encoding), newline=""),
                            delimiter=spec["delimiter"], strict=True)
        header = next(reader, [])
    except UnicodeDecodeError:
        raise MappingError(f"{role}: decoding failed. Verify source encoding.") from None
    except csv.Error:
        raise MappingError(f"{role}: malformed header. Check quoting.") from None
    if not header or not all(map(label, header)) or any('"' in h for h in header):
        raise MappingError(f"{role}: malformed header. Check blank cells, whitespace and quotes.")
    if len(set(header)) != len(header):
        raise MappingError(f"{role}: duplicate headers. Give each column a unique name.")
    if len(header) == 1:
        raise MappingError(f"{role}: one column read. Check the delimiter.")
    missing = set(spec["columns"].values()) - set(header)
    extra = len(set(header) - set(spec["columns"].values()))
    if missing:
        raise MappingError(f"{role}: missing {len(missing)} configured headers, {extra} extra. Check mapping.")
    indices = [header.index(spec["columns"][field]) for field in fields]
    records = []
    with target.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        metadata = {}
        for line, row in audit.csv_records(reader, metadata):
            records.append({"source_end_line": line})
            # Keep even malformed rows in the audit so a shared key is quarantined.
            key = row[indices[0]] if indices[0] < len(row) else ""
            key = key if audit.ID.fullmatch(key) else ""
            if len(row) != len(header):
                writer.writerow([key])
                continue
            _, other, amount, currency = (row[i] for i in indices)
            if statuses is not None:
                other = statuses.get(other, "")
            elif not audit.ID.fullmatch(other):
                other = ""
            if spec["decimal"] == ",":
                amount = "" if "." in amount else amount.replace(",", ".")
            try:
                amount = audit.money(audit.cents(amount))
            except ValueError:
                amount = ""
            if not re.fullmatch("[A-Z]{3}", currency):
                currency = ""
            writer.writerow([key, other, amount, currency])
    return dict(sha256=hashlib.sha256(data).hexdigest(), header=[header[i] for i in indices],
                encoding=encoding, ignored_extra_columns=extra, input_rows=len(records), records=records, **metadata)


def classify(source, audited):
    accepted = {line: key for key, info in audited["accepted_sources"].items()
                for line in info["lines"]}
    for line, record in enumerate(source["records"], 2):
        record["preview_line"] = line
        if line in accepted:
            record["accepted_id"] = accepted[line]
        else:
            record["rejected"] = True
    source.update(accepted_rows=len(accepted), rejected_rows=source["input_rows"] - len(accepted))


def run(args):
    mapping = read_bytes(args.config)
    config = json.loads(mapping.decode("utf-8-sig"), object_pairs_hook=unique_object)
    validate(config)
    sources = {}
    with tempfile.TemporaryDirectory() as directory:
        orders = Path(directory) / "orders.csv"
        payments = Path(directory) / "remittances.csv"
        sources["orders"] = stage(args.orders, orders, config["orders"],
                                  audit.ORDER_FIELDS, config["statuses"])
        sources["remittances"] = stage(args.remittances, payments, config["remittances"],
                                       audit.PAY_FIELDS, None)
        report, ledger = audit.reconcile(orders, payments, config["currency"])
        for name, source in sources.items():
            classify(source, report["inputs"][name])
            if source["ignored_extra_columns"]:
                print(f"{name}: {source['ignored_extra_columns']} extra columns ignored. Check mapping.",
                      file=sys.stderr)
        result = dict(status=report["status"], review=report["review"], mapping=config, sources=sources,
                      mapping_sha256=hashlib.sha256(mapping).hexdigest(),
                      preview_audit=report, preview_ledger=ledger)
        args.out_dir.mkdir(mode=0o700)
        with (args.out_dir / "preview.json").open("x", encoding="utf-8") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        if report["status"] != "provisional":
            for path in (orders, payments):
                with (args.out_dir / path.name).open("xb") as stream:
                    stream.write(path.read_bytes())
    print(report["status"])
    return 2 if report["status"] == "provisional" else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--config", type=Path, required=True, help="explicit JSON mapping")
    parser.add_argument("--orders", type=Path, required=True, help="configured order export")
    parser.add_argument("--remittances", type=Path, required=True, help="configured gross principal export")
    parser.add_argument("--out-dir", type=Path, required=True, help="new private preview directory")
    args = parser.parse_args()
    try:
        return run(args)
    except (OSError, ValueError, csv.Error, TypeError, RecursionError) as exc:
        reason = str(exc) if isinstance(exc, MappingError) else "Check mapping JSON, CSV quoting, file limits and fresh output directory."
        print(f"Mapping failed: {reason}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
