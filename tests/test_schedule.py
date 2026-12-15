"""Controlled tests for the course schedule. Author: Emory Bruington."""
import unittest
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


if __name__ == "__main__":
    unittest.main()
