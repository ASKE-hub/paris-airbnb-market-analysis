"""Reproducible, aggregate-only analysis of a Paris listings snapshot.

The original notebook/figures are historical artifacts. This module does not
reproduce their results without the original dataset or infer causal effects.
"""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tempfile

REQUIRED_COLUMNS = {"host_since", "city", "neighbourhood", "accommodates", "price"}
INTERPRETATION = (
    "Listings are grouped by the host's start date in one snapshot. "
    "Counts are not yearly new hosts; cohort mean prices are not historical prices "
    "or evidence of a regulation effect."
)


class InputError(ValueError):
    """A fixed diagnostic; never includes a listing, identifier or local path."""


def iso_date(value: str) -> date:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("INVALID_DATE")
    return date.fromisoformat(value)


def _new_group():
    return {"listing_count": 0, "_price_total": Decimal(0),
            "_host_ids": set(), "missing_host_id_count": 0}


def _add(group, price, host_id):
    group["listing_count"] += 1
    group["_price_total"] += price
    if host_id:
        group["_host_ids"].add(host_id)
    else:
        group["missing_host_id_count"] += 1


def _finish(group):
    return {
        "listing_count": group["listing_count"],
        "mean_price": format(
            (group["_price_total"] / group["listing_count"]).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP), ".2f"),
        "observed_distinct_host_ids": (
            len(group["_host_ids"]) if not group["missing_host_id_count"] else None),
        "missing_host_id_count": group["missing_host_id_count"],
    }


def analyze_csv(path, *, as_of, dataset_kind, currency, encoding="utf-8-sig",
                max_rows=100000, max_bytes=50 * 1024 * 1024):
    """Analyze one bounded CSV snapshot; return aggregates, never source rows."""
    if dataset_kind not in {"public", "synthetic"}:
        raise InputError("DATASET_KIND_REQUIRED")
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        raise InputError("INVALID_CURRENCY_CODE")
    if type(max_rows) is not int or not 1 <= max_rows <= 1000000:
        raise InputError("INVALID_ROW_LIMIT")
    if type(max_bytes) is not int or not 1 <= max_bytes <= 50 * 1024 * 1024:
        raise InputError("INVALID_BYTE_LIMIT")
    try:
        snapshot = iso_date(as_of)
    except (ValueError, TypeError):
        raise InputError("INVALID_SNAPSHOT_DATE") from None

    source = Path(path)
    # Bound the actual read, rather than a stale stat result. Hash and parse
    # the same immutable bytes even if another process replaces the source.
    with source.open("rb") as stream:
        snapshot_bytes = stream.read(max_bytes + 1)
    if len(snapshot_bytes) > max_bytes:
        raise InputError("INPUT_BYTE_LIMIT_EXCEEDED")
    source_sha256 = hashlib.sha256(snapshot_bytes).hexdigest()
    snapshot_text = snapshot_bytes.decode(encoding)
    # Validate decoded characters so valid multibyte encodings are supported.
    # Include headers and ignored fields before filtering or publishing output.
    if "\x00" in snapshot_text:
        raise InputError("NUL_CHARACTER_IN_CSV")

    rows_seen = paris_rows = accepted = 0
    rejected = Counter()
    by_year = {}
    by_neighbourhood = {}
    host_dates = {}
    with io.StringIO(snapshot_text, newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        if not REQUIRED_COLUMNS.issubset(fields):
            raise InputError("MISSING_REQUIRED_COLUMNS")
        if len(set(fields)) != len(fields):
            raise InputError("DUPLICATE_COLUMNS")
        for row in reader:
            rows_seen += 1
            if rows_seen > max_rows:
                raise InputError("ROW_LIMIT_EXCEEDED")
            if None in row or any(value is None for value in row.values()):
                rejected["MALFORMED_ROW"] += 1
                continue
            if row["city"].strip().casefold() != "paris":
                continue
            paris_rows += 1
            try:
                started = iso_date(row["host_since"].strip())
                if started > snapshot:
                    raise ValueError()
            except (ValueError, TypeError):
                rejected["INVALID_OR_FUTURE_HOST_DATE"] += 1
                continue
            try:
                price = Decimal(row["price"].strip())
                if not price.is_finite() or not Decimal(0) < price <= Decimal("1e9"):
                    raise ValueError()
            except (InvalidOperation, ValueError, TypeError):
                rejected["INVALID_PRICE"] += 1
                continue
            try:
                guests = Decimal(row["accommodates"].strip())
                if not guests.is_finite() or guests < 1 or guests != guests.to_integral_value():
                    raise ValueError()
            except (InvalidOperation, ValueError, TypeError):
                rejected["INVALID_ACCOMMODATES"] += 1
                continue
            neighbourhood = row["neighbourhood"].strip()
            if not neighbourhood:
                rejected["MISSING_NEIGHBOURHOOD"] += 1
                continue
            # Host identifiers are used only in memory for distinct counts.
            host_id = (row.get("host_id") or "").strip()
            if host_id:
                host_dates.setdefault(host_id, set()).add(started)
            _add(by_year.setdefault(started.year, _new_group()), price, host_id)
            _add(by_neighbourhood.setdefault(neighbourhood, _new_group()), price, host_id)
            accepted += 1

    return {
        "schema_version": 1,
        "dataset_kind": dataset_kind,
        "as_of": snapshot.isoformat(),
        "currency": currency,
        "source_sha256": source_sha256,
        "interpretation": INTERPRETATION,
        "quality": {
            "rows_seen": rows_seen,
            "paris_rows": paris_rows,
            "accepted_paris_rows": accepted,
            "rejected_rows": sum(rejected.values()),
            "rejection_reasons": dict(sorted(rejected.items())),
            "host_ids_with_inconsistent_start_dates": sum(
                len(dates) > 1 for dates in host_dates.values()),
        },
        "by_host_start_year": [
            {"host_start_year": year, **_finish(by_year[year])}
            for year in sorted(by_year)
        ],
        "by_neighbourhood": [
            {"neighbourhood": name, **_finish(by_neighbourhood[name])}
            for name in sorted(by_neighbourhood)
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--as-of", required=True, help="Snapshot date: YYYY-MM-DD")
    parser.add_argument("--dataset-kind", choices=("public", "synthetic"), required=True)
    parser.add_argument("--currency", required=True, help="Input price currency, e.g. EUR")
    parser.add_argument("--encoding", default="utf-8-sig")
    parser.add_argument("--max-rows", type=int, default=100000)
    parser.add_argument("--max-bytes", type=int, default=50 * 1024 * 1024)
    args = parser.parse_args(argv)
    try:
        if (args.input.resolve() == args.output.resolve()
                or (args.output.exists() and args.input.samefile(args.output))):
            raise InputError("OUTPUT_MUST_NOT_REPLACE_INPUT")
        result = analyze_csv(
            args.input, as_of=args.as_of, dataset_kind=args.dataset_kind,
            currency=args.currency, encoding=args.encoding, max_rows=args.max_rows,
            max_bytes=args.max_bytes)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        # Close before reopening/replacing for Windows compatibility. Keep the
        # temporary file on the destination filesystem for an atomic replace.
        with tempfile.NamedTemporaryFile(dir=args.output.parent, prefix=".cohort-",
                                         suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
        try:
            temporary.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                                 encoding="utf-8")
            temporary.replace(args.output)
        finally:
            temporary.unlink(missing_ok=True)
    except InputError as exc:
        print(json.dumps({"status": "INPUT_REJECTED", "reason": str(exc)}), file=sys.stderr)
        return 2
    except (OSError, UnicodeError, csv.Error, LookupError, InvalidOperation):
        print(json.dumps({"status": "INPUT_OR_OUTPUT_UNAVAILABLE"}), file=sys.stderr)
        return 2
    print(json.dumps({"status": "AGGREGATES_WRITTEN",
                      "dataset_kind": result["dataset_kind"],
                      "accepted_paris_rows": result["quality"]["accepted_paris_rows"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
