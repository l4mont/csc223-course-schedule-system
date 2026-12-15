"""Controlled tests for the course schedule. Author: Emory Bruington."""
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO
from main import run_menu, main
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


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.schedule = Schedule()
        self.first = make_item("BIO", "141", "D01", "Smith,Jordan")
        self.second = make_item("BIO", "141", "D02", "Jones,Avery")
        self.third = make_item("CSC", "223", "D01", "SMITH,Taylor")
        for item in (self.third, self.second, self.first):
            self.schedule.add_entry(item)

    def test_exact_key_normalizes_user_input(self):
        self.assertIs(self.schedule.get_section(" bio ", " 141 ", " d01 "), self.first)

    def test_unknown_full_key_returns_none(self):
        self.assertIsNone(self.schedule.get_section("BIO", "141", "D99"))

    def test_subject_only_is_sorted(self):
        self.assertEqual(self.schedule.search(subject="bio"), [self.first, self.second])

    def test_subject_and_catalog_filters(self):
        self.assertEqual(self.schedule.search(subject=" BIO ", catalog="141"),
                         [self.first, self.second])

    def test_section_only_is_supported(self):
        self.assertEqual(self.schedule.search(section=" d01 "), [self.first, self.third])

    def test_surname_is_case_insensitive_and_exact(self):
        self.assertEqual(self.schedule.search(instructor=" sMiTh "), [self.first, self.third])
        self.assertEqual(self.schedule.search(instructor="Smi"), [])

    def test_combined_fields_and_surname_narrow_result(self):
        self.assertEqual(self.schedule.search(subject="BIO", catalog="141", instructor="jones"),
                         [self.second])

    def test_complete_key_and_wrong_surname_do_not_match(self):
        self.assertEqual(self.schedule.search("BIO", "141", "D01", "Jones"), [])

    def test_no_match_and_catalog_prefix_are_not_matches(self):
        self.assertEqual(self.schedule.search(subject="ZZZ"), [])
        self.assertEqual(self.schedule.search(catalog="14"), [])

    def test_blank_search_and_incomplete_full_key_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "at least one"):
            self.schedule.search(" ", "", None, " ")
        with self.assertRaises(ValueError):
            self.schedule.get_section("BIO", "141", " ")

    def test_search_does_not_modify_storage(self):
        before = self.schedule.all_entries()
        self.schedule.search(instructor="Smith")
        self.assertEqual(self.schedule.all_entries(), before)
        self.assertEqual(self.schedule.search("BIO", "141", "D01"), [self.first])


class MenuTests(unittest.TestCase):
    def setUp(self):
        self.schedule = Schedule()
        self.schedule.add_entry(make_item())

    def session(self, inputs):
        out = StringIO()
        with patch("builtins.input", side_effect=inputs), redirect_stdout(out):
            run_menu(self.schedule)
        return out.getvalue()

    def test_full_key_search_then_exit(self):
        text = self.session(["2", "bio", "141", "d01", "0"])
        self.assertIn("Smith,Jordan", text)
        self.assertIn("Total results: 1", text)
        self.assertTrue(text.rstrip().endswith("Goodbye."))

    def test_invalid_choice_no_match_and_blank_search_recover(self):
        text = self.session(["wrong", "3", "ZZZ", "", "", "3", "", "", "", "0"])
        self.assertIn("Invalid selection", text)
        self.assertIn("No matching courses found.", text)
        self.assertIn("Enter at least one search field.", text)
        self.assertIn("Total results: 0", text)

    def test_surname_and_combined_menu_options(self):
        text = self.session(["4", " SMITH ", "5", "BIO", "141", "", "Smith", "0"])
        self.assertEqual(text.count("Total results: 1"), 2)

    def test_display_all_and_incomplete_full_key(self):
        text = self.session(["1", "2", "BIO", "141", "", "0"])
        self.assertIn("Total results: 1", text)
        self.assertIn("must be nonblank", text)

    def test_missing_csv_is_reported_without_a_traceback(self):
        out = StringIO()
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(out):
            code = main(Path(folder) / "missing.csv")
        self.assertEqual(code, 1)
        self.assertIn("Cannot open missing.csv", out.getvalue())

    def test_end_of_input_exits_cleanly(self):
        text = self.session([EOFError()])
        self.assertIn("Goodbye.", text)


class CsvEdgeTests(unittest.TestCase):
    setUp = CsvLoadingTests.setUp
    write_rows = CsvLoadingTests.write_rows

    def test_duplicate_csv_warning_identifies_line_and_retains_first(self):
        self.write_rows([["BIO", "141", "D01", "DED", "8W1", "4", "12", "30", "Smith,Jordan"],
                         ["bio", "141", "d01", "DED", "8W1", "4", "22", "30", "Jones,Avery"]])
        schedule = Schedule()
        self.assertEqual(schedule.load_csv(self.path), 1)
        self.assertEqual(schedule.get_section("BIO", "141", "D01").instructor, "Smith,Jordan")
        self.assertIn("CSV line 3: Duplicate key", schedule.warnings[0])

    def test_missing_required_text_and_negative_numeric_rows_are_skipped(self):
        self.write_rows([[" ", "141", "D01", "DED", "8W1", "4", "12", "30", "Smith,Jordan"],
                         ["BIO", "141", "D01", "DED", "8W1", "4", "-1", "30", "Smith,Jordan"]])
        schedule = Schedule()
        self.assertEqual(schedule.load_csv(self.path), 0)
        self.assertEqual(len(schedule.warnings), 2)

    def test_extra_csv_field_is_reported(self):
        self.write_rows([["BIO", "141", "D01", "DED", "8W1", "4", "12", "30", "Smith,Jordan", "extra"]])
        schedule = Schedule()
        self.assertEqual(schedule.load_csv(self.path), 0)
        self.assertIn("Too many fields", schedule.warnings[0])

    def test_truncated_row_is_reported(self):
        self.write_rows([["BIO", "141", "D01"]])
        schedule = Schedule()
        self.assertEqual(schedule.load_csv(self.path), 0)
        self.assertIn("skipped", schedule.warnings[0])

    def test_broken_csv_quotes_stop_loading(self):
        self.path.write_text(",".join(Schedule.REQUIRED_COLUMNS) + '\n"unterminated', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Invalid CSV"):
            Schedule().load_csv(self.path)

    def test_nonstring_search_criteria_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "must be text"):
            Schedule().search(catalog=141)


class SuppliedCsvTests(unittest.TestCase):
    def test_full_surname_search_includes_all_lecture_and_lab_rows(self):
        schedule = Schedule()
        schedule.load_csv(Path(__file__).resolve().parents[1] / "courses.csv")
        self.assertEqual([item.get_key() for item in schedule.search(instructor="abrahams")],
                         [("BIO", "141", "D01"), ("BIO", "142", "D01"),
                          ("BIO", "142", "D01L"), ("BIO", "142", "D02"),
                          ("BIO", "142", "D02L")])

    def test_known_source_rows_and_read_only_loading(self):
        path = Path(__file__).resolve().parents[1] / "courses.csv"
        before = path.read_bytes()
        schedule = Schedule()
        schedule.load_csv(path)
        first = schedule.get_section("BIO", "141", "D01")
        self.assertEqual((first.instructor, first.units, first.tot_enrl, first.cap_enrl),
                         ("Abrahams,Shaheem", 4, 19, 30))
        second = schedule.get_section("ITE", "115", "D01")
        self.assertEqual((second.instructor, second.units, second.tot_enrl, second.cap_enrl),
                         ("Jones,Doretha", 3, 19, 24))
        self.assertEqual(schedule.search("BIO", "141", instructor="Abrahams"), [first])
        self.assertEqual(before, path.read_bytes())


if __name__ == "__main__":
    unittest.main()
