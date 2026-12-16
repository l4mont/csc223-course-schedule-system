"""Unit tests for both tree maps, the schedule wrapper, CSV, and menu."""
import csv
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from main import main, run_menu
from schedule import Schedule
from schedule_item import ScheduleItem
from search_trees import BSTMap, AVLTreeMap

MAPS = (BSTMap, AVLTreeMap)
BACKENDS = ("BST", "AVL")
CSV_PATH = Path(__file__).with_name("courses_2023.csv")


def item(subject="BIO", catalog="141", section="01HL", instructor="Smith,Jordan"):
    return ScheduleItem(subject, catalog, section, "LAB", "1", 0, 12, 30, instructor)


class TreeMapTests(unittest.TestCase):
    def test_empty_and_single_node_height(self):
        for cls in MAPS:
            with self.subTest(tree=cls.__name__):
                tree = cls()
                self.assertEqual(tree.height(), -1)
                self.assertEqual(list(tree.inorder_items()), [])
                self.assertIsNone(tree.search(10))
                tree.insert(10, "ten")
                self.assertEqual(tree.height(), 0)
                self.assertEqual(tree.search(10), "ten")

    def test_ordered_insertions(self):
        for cls, height in ((BSTMap, 2), (AVLTreeMap, 1)):
            with self.subTest(tree=cls.__name__):
                tree = cls()
                for key in (10, 20, 30):
                    tree.insert(key, str(key))
                self.assertEqual(tree.height(), height)
                self.assertEqual([tree.search(k) for k in (10, 20, 30)], ["10", "20", "30"])

    def test_unordered_search_replacement_and_inorder(self):
        for cls in MAPS:
            with self.subTest(tree=cls.__name__):
                tree = cls()
                for key in (20, 10, 30, 25, 5):
                    tree.insert(key, str(key))
                self.assertEqual(tree.search(25), "25")
                old_height = tree.height()
                tree.insert(25, "replacement")
                self.assertEqual(tree.search(25), "replacement")
                self.assertEqual(tree.height(), old_height)
                self.assertEqual(list(tree.inorder_items()), [(5, "5"), (10, "10"), (20, "20"),
                                                               (25, "replacement"), (30, "30")])
                self.assertIsNone(tree.search(99))

    def test_all_four_avl_rotation_patterns(self):
        for keys in ((30, 20, 10), (10, 20, 30), (30, 10, 20), (10, 30, 20)):
            with self.subTest(keys=keys):
                tree = AVLTreeMap()
                for key in keys:
                    tree.insert(key, str(key))
                self.assertEqual(tree.height(), 1)
                self.assertEqual([k for k, _ in tree.inorder_items()], [10, 20, 30])
                self.assertEqual([tree.search(k) for k in keys], [str(k) for k in keys])

    def test_avl_public_height_ignores_cached_height(self):
        tree = AVLTreeMap()
        for key in (10, 20, 30):
            tree.insert(key, key)
        # Deliberately corrupt the cache only inside this test, never in the program.
        tree._root.height = 999
        self.assertEqual(tree.height(), 1)


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.first = item()
        self.second = item(section="02H", instructor="Jones,Avery")
        self.third = item("CSC", "223", "01HL", "SMITH,Taylor")
        self.schedules = [Schedule(name) for name in BACKENDS]
        for schedule in self.schedules:
            for record in (self.third, self.second, self.first):
                self.assertTrue(schedule.add_entry(record))

    def test_normalization_and_leading_zero_section(self):
        for s in self.schedules:
            self.assertIs(s.get_section(" bio ", " 141 ", " 01hl "), self.first)
            self.assertEqual(self.first.get_key(), ("BIO", "141", "01HL"))
            self.assertIsNone(s.get_section("BIO", "141", "1HL"))

    def test_list_order_and_fresh_result(self):
        for s in self.schedules:
            rows = s.all_entries()
            self.assertEqual(rows, [self.first, self.second, self.third])
            rows.clear()
            self.assertEqual(s.all_entries(), [self.first, self.second, self.third])

    def test_partial_key_filters(self):
        for s in self.schedules:
            self.assertEqual(s.search(subject="bio"), [self.first, self.second])
            self.assertEqual(s.search(subject="BIO", catalog="141"), [self.first, self.second])
            self.assertEqual(s.search(section="01hl"), [self.first, self.third])

    def test_instructor_and_combined_filters(self):
        for s in self.schedules:
            self.assertEqual(s.search(instructor=" sMiTh "), [self.first, self.third])
            self.assertEqual(s.search(subject="BIO", catalog="141", instructor="Jones"), [self.second])
            self.assertEqual(s.search("BIO", "141", "01HL", "Jones"), [])
            self.assertEqual(s.search(instructor="Smi"), [])

    def test_absent_keys_and_no_matches(self):
        for s in self.schedules:
            self.assertIsNone(s.get_section("ZZZ", "999", "01"))
            self.assertEqual(s.search(subject="ZZZ"), [])

    def test_duplicate_retains_first_record(self):
        for s in self.schedules:
            self.assertFalse(s.add_entry(item(instructor="Replacement,A")))
            self.assertIs(s.get_section("BIO", "141", "01HL"), self.first)
            self.assertEqual(len(s.all_entries()), 3)
            self.assertIn("Duplicate key", s.warnings[0])

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            Schedule("invalid")
        for s in self.schedules:
            with self.assertRaises(ValueError):
                s.search(" ", "", None)
            with self.assertRaises(ValueError):
                s.get_section("BIO", "141", " ")
            with self.assertRaises(ValueError):
                s.search(catalog=141)


class CsvTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = CSV_PATH.read_bytes()
        with CSV_PATH.open(encoding="utf-8-sig", newline="") as source:
            cls.raw = list(csv.DictReader(source))
        # Independent first-record reference from CSV rows, not from the trees.
        cls.expected = {}
        for row in cls.raw:
            key = (row["Subject"].strip().upper(), row["Catalog"].strip(), row["Section"].strip().upper())
            cls.expected.setdefault(key, (
                row["Component"].strip(), row["Session"].strip(), int(row["Units"]),
                int(row["TotEnrl"]), int(row["CapEnrl"]), row["Instructor"].strip()))
        cls.bst, cls.avl = Schedule("BST"), Schedule("AVL")
        cls.counts = [s.load_csv(CSV_PATH) for s in (cls.bst, cls.avl)]

    def test_csv_row_and_unique_key_counts(self):
        self.assertEqual(len(self.raw), 521)
        self.assertEqual(sum(row["DUP"].strip() == "DUP" for row in self.raw), 12)
        self.assertEqual(len(self.expected), 509)
        self.assertEqual(self.counts, [509, 509])
        for s in (self.bst, self.avl):
            self.assertEqual(s.rows_read, 521)
            self.assertEqual(len(s.warnings), 12)
            self.assertTrue(all("Duplicate key" in w for w in s.warnings))
        self.assertEqual(CSV_PATH.read_bytes(), self.before)

    def test_full_csv_values_order_and_backend_parity(self):
        self.assertEqual(self.bst.all_entries(), self.avl.all_entries())
        for s in (self.bst, self.avl):
            self.assertEqual([v.get_key() for v in s.all_entries()], sorted(self.expected))
            for key, expected in self.expected.items():
                v = s.get_section(*key)
                self.assertIsNotNone(v)
                self.assertEqual((v.component, v.session, v.units, v.tot_enrl, v.cap_enrl, v.instructor), expected)

    def test_full_csv_filters_and_known_duplicate(self):
        for s in (self.bst, self.avl):
            self.assertEqual(s.get_section("ETR", "237", "B20H").instructor, "Frank,Jean F")
            self.assertEqual(s.get_section("UMS", "295", "B50H").instructor, "Bellows,Alan Scott")
            self.assertEqual(s.get_section("AIR", "154", "01HL").instructor, "Scott,Terrence D")
            expected = [k for k, v in sorted(self.expected.items())
                        if k[:2] == ("AIR", "154") and v[-1].split(",", 1)[0].casefold() == "scott"]
            self.assertEqual([v.get_key() for v in s.search("AIR", "154", instructor="Scott")], expected)
        self.assertEqual(self.bst.search(instructor="Scott"), self.avl.search(instructor="Scott"))
        self.assertEqual(self.bst.search(subject="AIR"), self.avl.search(subject="AIR"))

    def test_full_csv_structural_heights(self):
        self.assertEqual(self.bst.height(), 508)
        self.assertEqual(self.avl.height(), 8)

    def test_bad_csv_and_missing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.csv"
            for name in BACKENDS:
                s = Schedule(name)
                with self.assertRaises(FileNotFoundError):
                    s.load_csv(path)
                path.write_text("Subject,Catalog\nBIO,141\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Missing CSV columns"):
                    s.load_csv(path)
                path.unlink()

    def test_invalid_row_is_warned_and_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.csv"
            with path.open("w", encoding="utf-8-sig", newline="") as target:
                writer = csv.writer(target)
                writer.writerow(Schedule.REQUIRED_COLUMNS)
                writer.writerow(["BIO", "141", "01HL", "LAB", "1", "bad", "12", "30", "Smith,Jordan"])
                writer.writerow(["BIO", "141", "02H", "LEC", "1", "3", "12", "30", "Jones,Avery"])
            for name in BACKENDS:
                s = Schedule(name)
                self.assertEqual(s.load_csv(path), 1)
                self.assertEqual(s.rows_read, 2)
                self.assertEqual(s.all_entries()[0].section, "02H")
                self.assertIn("CSV line 2: skipped", s.warnings[0])


class MenuTests(unittest.TestCase):
    def setUp(self):
        self.bst, self.avl = Schedule("BST"), Schedule("AVL")
        for s in (self.bst, self.avl):
            for code in ("01", "02", "03"):
                s.add_entry(item(section=code))

    def session(self, inputs):
        output = StringIO()
        with patch("builtins.input", side_effect=inputs), redirect_stdout(output):
            run_menu(self.bst, self.avl)
        return output.getvalue()

    def test_switch_list_and_display_heights(self):
        text = self.session(["1", "7", "6", "2", "1", "7", "0"])
        self.assertEqual(text.count("Total results: 3"), 2)
        self.assertIn("Active backend: BST", text)
        self.assertIn("Active backend: AVL", text)
        self.assertIn("BST tree height: 2 edges", text)
        self.assertIn("AVL tree height: 1 edges", text)
        self.assertTrue(text.strip().endswith("Goodbye."))

    def test_successful_and_unsuccessful_searches(self):
        text = self.session(["2", "BIO", "141", "01", "3", "ZZZ", "", "",
                             "6", "AVL", "4", "Smith", "5", "BIO", "141", "02", "Smith", "0"])
        self.assertEqual(text.count("Total results: 1"), 2)
        self.assertIn("Total results: 3", text)
        self.assertIn("No matching courses found.", text)
        self.assertIn("Total results: 0", text)

    def test_invalid_choice_backend_and_blank_search_recover(self):
        text = self.session(["9", "6", "wrong", "3", "", "", "", "0"])
        self.assertIn("Invalid selection", text)
        self.assertIn("Invalid backend", text)
        self.assertIn("Enter at least one search field", text)
        self.assertTrue(text.strip().endswith("Goodbye."))

    def test_missing_file_is_friendly(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(StringIO()) as output:
            self.assertEqual(main(Path(directory) / "missing.csv"), 1)
        self.assertIn("Cannot open missing.csv", output.getvalue())

    def test_end_of_input_exits(self):
        self.assertIn("Goodbye.", self.session([EOFError()]))


if __name__ == "__main__":
    unittest.main()
