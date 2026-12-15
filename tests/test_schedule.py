"""Controlled tests for the course schedule. Author: Emory Bruington."""
import unittest
import csv
import tempfile
from pathlib import Path
from schedule import Schedule
from dataclasses import FrozenInstanceError
from schedule_item import ScheduleItem


def make_item(subject="BIO", catalog="141", section="D01", instructor="Smith,Jordan"):
    return ScheduleItem(subject, catalog, section, "DED", "8W1", 4, 12, 30, instructor)


class ScheduleItemTests(unittest.TestCase):
    def test_key_is_normalized_and_catalog_remains_text(self):
        item = make_item(" bio ", " 0141 ", " d01 ")
        self.assertEqual(item.get_key(), ("BIO", "0141", "D01"))
        self.assertIsInstance(item.catalog, str)

    def test_record_is_frozen(self):
        item = make_item()
        with self.assertRaises(FrozenInstanceError):
            item.section = "D02"

    def test_invalid_record_is_rejected(self):
        for field, value in [("subject", " "), ("catalog", 141), ("units", -1)]:
            values = dict(subject="BIO", catalog="141", section="D01", component="DED",
                          session="8W1", units=4, tot_enrl=12, cap_enrl=30,
                          instructor="Smith,Jordan")
            values[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                ScheduleItem(**values)

    def test_display_includes_all_fields(self):
        self.assertEqual(make_item().format_row().split(),
                         ["BIO", "141", "D01", "DED", "8W1", "4", "12", "30", "Smith,Jordan"])


class CsvLoadingTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / "fixture.csv"

    def write_rows(self, rows, headers=None):
        with self.path.open("w", encoding="utf-8-sig", newline="") as target:
            writer = csv.writer(target)
            writer.writerow(headers or Schedule.REQUIRED_COLUMNS)
            writer.writerows(rows)

    def test_valid_csv_loads_all_rows_and_numeric_types(self):
        self.write_rows([[" bio ", "141", " d01 ", "DED", "8W1", "4", "12", "30", "Smith,Jordan"],
                         ["BIO", "142", "D01", "LAB", "8W1", "0", "0", "30", "Jones,Avery"]])
        before = self.path.read_bytes()
        schedule = Schedule()
        self.assertEqual(schedule.load_csv(self.path), 2)
        self.assertEqual([x.get_key() for x in schedule.all_entries()],
                         [("BIO", "141", "D01"), ("BIO", "142", "D01")])
        self.assertEqual(schedule.all_entries()[0].units, 4)
        self.assertIsInstance(schedule.all_entries()[0].tot_enrl, int)
        self.assertEqual(schedule.warnings, [])
        self.assertEqual(self.path.read_bytes(), before)

    def test_duplicate_warns_and_keeps_first_record(self):
        schedule = Schedule()
        first = make_item()
        self.assertTrue(schedule.add_entry(first))
        self.assertFalse(schedule.add_entry(make_item(" bio ", "141", "d01", "Jones,Avery")))
        self.assertEqual(schedule.all_entries(), [first])
        self.assertIn("Duplicate key", schedule.warnings[0])

    def test_malformed_numeric_row_is_skipped_with_warning(self):
        self.write_rows([["BIO", "141", "D01", "DED", "8W1", "bad", "12", "30", "Smith,Jordan"],
                         ["BIO", "142", "D01", "DED", "8W1", "4", "12", "30", "Jones,Avery"]])
        schedule = Schedule()
        self.assertEqual(schedule.load_csv(self.path), 1)
        self.assertEqual(schedule.all_entries()[0].catalog, "142")
        self.assertIn("CSV line 2", schedule.warnings[0])

    def test_missing_column_stops_loading(self):
        self.write_rows([], ["Subject", "Catalog"])
        with self.assertRaisesRegex(ValueError, "Missing CSV columns"):
            Schedule().load_csv(self.path)

    def test_missing_file_raises_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            Schedule().load_csv(self.path)

    def test_empty_collection_returns_a_separate_list(self):
        schedule = Schedule()
        rows = schedule.all_entries()
        rows.append(make_item())
        self.assertEqual(schedule.all_entries(), [])


if __name__ == "__main__":
    unittest.main()
