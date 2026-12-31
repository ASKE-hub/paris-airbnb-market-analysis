"""Synthetic regression tests; no original/public listings are needed."""
from __future__ import annotations

import csv
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from paris_cohorts import InputError, analyze_csv, main

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/synthetic_listings.csv"
FIELDS = ["host_since", "city", "neighbourhood", "accommodates", "price", "host_id"]


class CohortTests(unittest.TestCase):
    def analyze(self, path, **overrides):
        kwargs = dict(as_of="2026-12-19", dataset_kind="synthetic", currency="EUR")
        kwargs.update(overrides)
        return analyze_csv(path, **kwargs)

    def write(self, folder, rows, fields=FIELDS):
        path = Path(folder) / "input.csv"
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(fields)
            writer.writerows(rows)
        return path

    def row(self, **overrides):
        value = dict(host_since="2014-05-01", city="Paris", neighbourhood="Elysee",
                     accommodates="2", price="100", host_id="synthetic-host")
        value.update(overrides)
        return [value[key] for key in FIELDS]

    def test_fixture_counts_listings_separately_from_hosts(self):
        result = self.analyze(FIXTURE)
        self.assertEqual(result["quality"], {
            "rows_seen": 7, "paris_rows": 6, "accepted_paris_rows": 3,
            "rejected_rows": 3,
            "rejection_reasons": {"INVALID_ACCOMMODATES": 1,
                                  "INVALID_OR_FUTURE_HOST_DATE": 1,
                                  "INVALID_PRICE": 1},
            "host_ids_with_inconsistent_start_dates": 0})
        self.assertEqual(result["by_host_start_year"], [
            {"host_start_year": 2014, "listing_count": 2, "mean_price": "150.00",
             "observed_distinct_host_ids": 1, "missing_host_id_count": 0},
            {"host_start_year": 2016, "listing_count": 1, "mean_price": "90.00",
             "observed_distinct_host_ids": 1, "missing_host_id_count": 0}])

    def test_price_aggregates_match_hand_calculation(self):
        result = self.analyze(FIXTURE)
        self.assertEqual(result["by_neighbourhood"], [
            {"neighbourhood": "Buttes-Montmartre", "listing_count": 1,
             "mean_price": "90.00", "observed_distinct_host_ids": 1,
             "missing_host_id_count": 0},
            {"neighbourhood": "Elysee", "listing_count": 2,
             "mean_price": "150.00", "observed_distinct_host_ids": 1,
             "missing_host_id_count": 0}])

    def test_provenance_determinism_and_no_host_identifier_output(self):
        first = self.analyze(FIXTURE)
        self.assertEqual(first, self.analyze(FIXTURE))
        self.assertEqual(first["source_sha256"], hashlib.sha256(FIXTURE.read_bytes()).hexdigest())
        encoded = json.dumps(first)
        self.assertNotIn("synthetic-host-", encoded)
        self.assertNotIn(str(FIXTURE), encoded)
        self.assertIn("not yearly new hosts", first["interpretation"])
        self.assertEqual(first["dataset_kind"], "synthetic")

    def test_missing_host_ids_are_unknown_not_listing_count(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.write(folder, [self.row(host_id=""), self.row()])
            result = self.analyze(path)
        year = result["by_host_start_year"][0]
        self.assertEqual(year["listing_count"], 2)
        self.assertEqual(year["missing_host_id_count"], 1)
        self.assertIsNone(year["observed_distinct_host_ids"])

    def test_host_id_column_is_optional(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.write(folder, [self.row()[:-1]], fields=FIELDS[:-1])
            result = self.analyze(path)
        self.assertIsNone(result["by_host_start_year"][0]["observed_distinct_host_ids"])

    def test_inconsistent_host_dates_reported_without_false_new_host_claim(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.write(folder, [self.row(), self.row(host_since="2015-05-01")])
            result = self.analyze(path)
        self.assertEqual(result["quality"]["host_ids_with_inconsistent_start_dates"], 1)

    def test_nonfinite_and_nonpositive_prices_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.write(folder, [self.row(price=value)
                                      for value in ("NaN", "Infinity", "-1", "0", "1e99999999")])
            result = self.analyze(path)
        self.assertEqual(result["quality"]["rejection_reasons"], {"INVALID_PRICE": 5})
        self.assertEqual(result["by_host_start_year"], [])

    def test_decimal_rounding_and_whole_number_capacity(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.write(folder, [self.row(price="100.10", accommodates="2.0"),
                                       self.row(price="100.11", host_id="synthetic-other")])
            result = self.analyze(path)
        self.assertEqual(result["by_host_start_year"][0]["mean_price"], "100.11")

    def test_bad_dates_missing_neighbourhood_and_capacity_rejected(self):
        rows = [self.row(host_since="not-a-date"), self.row(host_since="2014-02-30"),
                self.row(neighbourhood=" "), self.row(accommodates="1.5")]
        with tempfile.TemporaryDirectory() as folder:
            result = self.analyze(self.write(folder, rows))
        self.assertEqual(result["quality"]["rejected_rows"], 4)

    def test_city_filter_is_case_and_whitespace_tolerant(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.write(folder, [self.row(city=" PARIS "), self.row(city="Lyon", price="bad")])
            result = self.analyze(path)
        self.assertEqual(result["quality"]["rows_seen"], 2)
        self.assertEqual(result["quality"]["paris_rows"], 1)
        self.assertEqual(result["quality"]["accepted_paris_rows"], 1)
        self.assertEqual(result["quality"]["rejected_rows"], 0)

    def test_missing_or_duplicate_columns_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.write(folder, [], fields=FIELDS[:-2])
            with self.assertRaisesRegex(InputError, "^MISSING_REQUIRED_COLUMNS$"):
                self.analyze(path)
            path = self.write(folder, [], fields=FIELDS + ["price"])
            with self.assertRaisesRegex(InputError, "^DUPLICATE_COLUMNS$"):
                self.analyze(path)

    def test_row_limit_and_malformed_rows(self):
        with self.assertRaisesRegex(InputError, "^ROW_LIMIT_EXCEEDED$"):
            self.analyze(FIXTURE, max_rows=2)
        with tempfile.TemporaryDirectory() as folder:
            path = self.write(folder, [self.row()[:-3]])
            result = self.analyze(path)
        self.assertEqual(result["quality"]["rejection_reasons"], {"MALFORMED_ROW": 1})

    def test_short_rows_missing_optional_fields_are_malformed(self):
        for fields, row in [
            (FIELDS, self.row()[:-1]),
            (FIELDS + ["optional_note"], self.row()),
        ]:
            with self.subTest(fields=fields), tempfile.TemporaryDirectory() as folder:
                result = self.analyze(self.write(folder, [row], fields=fields))
            self.assertEqual(result["quality"]["rejection_reasons"], {"MALFORMED_ROW": 1})
            self.assertEqual(result["quality"]["accepted_paris_rows"], 0)
            self.assertEqual(result["by_host_start_year"], [])
            self.assertEqual(result["by_neighbourhood"], [])

    def test_explicit_empty_optional_fields_remain_valid(self):
        with tempfile.TemporaryDirectory() as folder:
            result = self.analyze(self.write(
                folder, [self.row(host_id="") + [""]], fields=FIELDS + ["optional_note"]))
        self.assertEqual(result["quality"]["accepted_paris_rows"], 1)
        self.assertEqual(result["quality"]["rejected_rows"], 0)
        self.assertIsNone(result["by_host_start_year"][0]["observed_distinct_host_ids"])

    def test_byte_limit_stops_before_an_expensive_input_read(self):
        with self.assertRaisesRegex(InputError, "^INPUT_BYTE_LIMIT_EXCEEDED$"):
            self.analyze(FIXTURE, max_bytes=1)

    def test_source_replacement_after_read_cannot_change_analyzed_bytes(self):
        old = ("host_since,city,neighbourhood,accommodates,price,host_id\n"
               "2014-05-01,Paris,SyntheticArea,2,100,synthetic\n").encode()
        new = old.replace(b",100,", b",200,")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"input.csv"
            path.write_bytes(old)
            modes = []
            class ReplacingReader(io.BytesIO):
                def __exit__(self, *args):
                    result = super().__exit__(*args)
                    path.write_bytes(new)
                    return result
            class ChangingSource:
                def stat(self):
                    return path.stat()
                def open(self, *args, **kwargs):
                    mode = args[0] if args else "r"
                    modes.append(mode)
                    return ReplacingReader(path.read_bytes()) if mode == "rb" else path.open(*args, **kwargs)
            with patch("paris_cohorts.Path", return_value=ChangingSource()):
                result = self.analyze(path)
            self.assertEqual(path.read_bytes(), new)
        self.assertEqual(modes, ["rb"])
        self.assertEqual(result["source_sha256"], hashlib.sha256(old).hexdigest())
        self.assertEqual(result["by_host_start_year"][0]["mean_price"], "100.00")

    def test_growing_source_actual_read_is_bounded_before_hash_or_parse(self):
        payload = FIXTURE.read_bytes()
        cap = len(payload) - 1
        requests = []
        class GrowingReader(io.BytesIO):
            def read(self, size=-1):
                requests.append(size)
                return super().read(size)
        class GrowingSource:
            class stat:
                st_size = 1
            def open(self, *args, **kwargs):
                return GrowingReader(payload) if args and args[0] == "rb" else io.StringIO(payload.decode())
        with patch("paris_cohorts.Path", return_value=GrowingSource()):
            with self.assertRaisesRegex(InputError, "^INPUT_BYTE_LIMIT_EXCEEDED$"):
                self.analyze(FIXTURE, max_bytes=cap)
        self.assertEqual(requests, [cap + 1])

    def test_cli_rejects_unterminated_quoted_field_without_output(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "input.csv"
            output = Path(folder) / "result.json"
            source.write_text(
                'host_since,city,neighbourhood,accommodates,price,host_id\n'
                '2014-05-01,Paris,SyntheticArea,2,100,"unterminated\n', encoding="utf-8")
            command = [sys.executable, "-B", "-m", "paris_cohorts", "--input", str(source),
                       "--output", str(output), "--as-of", "2026-12-21",
                       "--dataset-kind", "synthetic", "--currency", "EUR"]
            completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=10)
            self.assertEqual(completed.returncode, 2)
            self.assertEqual(json.loads(completed.stderr), {"status": "INPUT_OR_OUTPUT_UNAVAILABLE"})
            self.assertFalse(output.exists())

    def test_nul_csv_rejected_before_report_replacement(self):
        cases = [
            (FIELDS, self.row(neighbourhood="Synthetic\x00Area"), "utf-8"),
            (FIELDS, self.row(host_id="synthetic\x00host"), "utf-8"),
            (FIELDS + ["optional_note"], self.row(city="Lyon") + ["ignored\x00note"], "utf-8"),
            (FIELDS + ["optional\x00column"], self.row() + [""], "utf-8"),
            (FIELDS, self.row(neighbourhood="Synthetic\x00Area"), "utf-16"),
        ]
        for fields, row, encoding in cases:
            with self.subTest(fields=fields, row=row, encoding=encoding), tempfile.TemporaryDirectory() as folder:
                source = self.write(folder, [row], fields=fields)
                if encoding != "utf-8":
                    source.write_text(source.read_text(encoding="utf-8"), encoding=encoding)
                original = source.read_bytes()
                output = Path(folder) / "report.json"
                previous = b'{"previous": "synthetic report"}\n'
                output.write_bytes(previous)
                with patch("sys.stderr", new_callable=io.StringIO) as stderr, patch("sys.stdout", new_callable=io.StringIO) as stdout:
                    status = main([
                        "--input", str(source), "--output", str(output),
                        "--as-of", "2026-12-19", "--dataset-kind", "synthetic",
                        "--currency", "EUR", "--encoding", encoding])
                self.assertEqual(status, 2)
                self.assertEqual(json.loads(stderr.getvalue()), {
                    "status": "INPUT_REJECTED", "reason": "NUL_CHARACTER_IN_CSV"})
                self.assertEqual(stdout.getvalue(), "")
                self.assertEqual(output.read_bytes(), previous)
                self.assertEqual(source.read_bytes(), original)
                self.assertEqual(set(Path(folder).iterdir()), {source, output})

    def test_utf16_csv_without_nul_characters_remains_valid(self):
        with tempfile.TemporaryDirectory() as folder:
            source = self.write(folder, [self.row(neighbourhood="SyntheticArea")])
            source.write_text(source.read_text(encoding="utf-8"), encoding="utf-16")
            result = self.analyze(source, encoding="utf-16")
        self.assertEqual(result["quality"]["accepted_paris_rows"], 1)
        self.assertEqual(result["by_neighbourhood"][0]["neighbourhood"], "SyntheticArea")

    def test_bad_metadata_rejected(self):
        for kwargs, expected in [
            ({"dataset_kind": "unknown"}, "DATASET_KIND_REQUIRED"),
            ({"currency": "euros"}, "INVALID_CURRENCY_CODE"),
            ({"as_of": "tomorrow"}, "INVALID_SNAPSHOT_DATE"),
            ({"max_rows": 0}, "INVALID_ROW_LIMIT"),
            ({"max_rows": True}, "INVALID_ROW_LIMIT"),
            ({"max_bytes": True}, "INVALID_BYTE_LIMIT"),
        ]:
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(InputError, "^"+expected+"$"):
                self.analyze(FIXTURE, **kwargs)

    def test_cli_writes_actual_aggregates_and_preserves_input(self):
        before = FIXTURE.read_bytes()
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)/"result.json"
            command = [sys.executable, "-B", "-m", "paris_cohorts", "--input", str(FIXTURE),
                       "--output", str(output), "--as-of", "2026-12-19",
                       "--dataset-kind", "synthetic", "--currency", "EUR"]
            completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=10)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), self.analyze(FIXTURE))
            self.assertEqual(json.loads(completed.stdout)["accepted_paris_rows"], 3)
        self.assertEqual(FIXTURE.read_bytes(), before)

    def test_cli_refuses_overwriting_input_and_redacts_unavailable_path(self):
        before = FIXTURE.read_bytes()
        base = [sys.executable, "-B", "-m", "paris_cohorts", "--as-of", "2026-12-19",
                "--dataset-kind", "synthetic", "--currency", "EUR"]
        same = subprocess.run(base+["--input", str(FIXTURE), "--output", str(FIXTURE)],
                              cwd=ROOT, capture_output=True, text=True, timeout=10)
        self.assertEqual(same.returncode, 2)
        self.assertIn("OUTPUT_MUST_NOT_REPLACE_INPUT", same.stderr)
        self.assertEqual(FIXTURE.read_bytes(), before)
        with tempfile.TemporaryDirectory() as folder:
            missing = Path(folder)/"private-name.csv"
            run = subprocess.run(base+["--input", str(missing), "--output", str(Path(folder)/"out.json")],
                                 cwd=ROOT, capture_output=True, text=True, timeout=10)
        self.assertEqual(run.returncode, 2)
        self.assertNotIn(str(missing), run.stderr)
        self.assertIn("INPUT_OR_OUTPUT_UNAVAILABLE", run.stderr)

    def test_cli_refuses_hard_link_output_alias_and_preserves_source(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "input.csv"
            output = Path(folder) / "alias.json"
            original = FIXTURE.read_bytes()
            source.write_bytes(original)
            output.hardlink_to(source)
            completed = subprocess.run(
                [sys.executable, "-B", "-m", "paris_cohorts", "--input", str(source),
                 "--output", str(output), "--as-of", "2026-12-19",
                 "--dataset-kind", "synthetic", "--currency", "EUR"],
                cwd=ROOT, capture_output=True, text=True, timeout=10)
            self.assertEqual(completed.returncode, 2)
            self.assertEqual(json.loads(completed.stderr), {
                "status": "INPUT_REJECTED", "reason": "OUTPUT_MUST_NOT_REPLACE_INPUT"})
            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(output.read_bytes(), original)

    def test_failed_report_write_preserves_previous_output_and_cleans_temporary_file(self):
        original_write = Path.write_text
        for existing in (False, True):
            with self.subTest(existing=existing), tempfile.TemporaryDirectory() as folder:
                output = Path(folder) / "report.json"
                previous = b'{"previous": "synthetic report"}\n'
                if existing:
                    output.write_bytes(previous)

                def interrupted_write(path, *args, **kwargs):
                    original_write(path, "partial", encoding="utf-8")
                    raise OSError("synthetic write failure")

                with patch.object(Path, "write_text", interrupted_write), patch("sys.stderr", new_callable=io.StringIO) as stderr:
                    status = main([
                        "--input", str(FIXTURE), "--output", str(output),
                        "--as-of", "2026-12-19", "--dataset-kind", "synthetic", "--currency", "EUR"])
                self.assertEqual(status, 2)
                self.assertEqual(json.loads(stderr.getvalue()), {"status": "INPUT_OR_OUTPUT_UNAVAILABLE"})
                self.assertEqual(output.read_bytes() if existing else output.exists(),
                                 previous if existing else False)
                self.assertEqual(set(Path(folder).iterdir()), {output} if existing else set())

    def test_cli_replaces_existing_report_without_temporary_files(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "report.json"
            output.write_text("previous synthetic report", encoding="utf-8")
            with patch("sys.stdout", new_callable=io.StringIO):
                status = main([
                    "--input", str(FIXTURE), "--output", str(output),
                    "--as-of", "2026-12-19", "--dataset-kind", "synthetic", "--currency", "EUR"])
            self.assertEqual(status, 0)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), self.analyze(FIXTURE))
            self.assertEqual(set(Path(folder).iterdir()), {output})


if __name__ == "__main__":
    unittest.main()
