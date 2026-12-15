"""Load and query a read-only course schedule. Author: Emory Bruington."""
import csv
from pathlib import Path
from schedule_item import ScheduleItem, normalize_key


class Schedule:
    """Map each normalized section key to one validated ScheduleItem.

    Malformed data rows and later repeated keys are reported and skipped.
    Missing files, missing headers and broken CSV structure stop loading.
    """
    REQUIRED_COLUMNS = ("Subject", "Catalog", "Section", "Component", "Session",
                        "Units", "TotEnrl", "CapEnrl", "Instructor")

    def __init__(self) -> None:
        self.__entries: dict[tuple[str, str, str], ScheduleItem] = {}
        self.warnings: list[str] = []

    def add_entry(self, item: ScheduleItem) -> bool:
        """Store one new item, or warn and return False for a repeated key."""
        if not isinstance(item, ScheduleItem):
            raise TypeError("A schedule entry must be a ScheduleItem.")
        key = item.get_key()
        if key in self.__entries:
            self.warnings.append(f"Duplicate key {key}: later record skipped.")
            return False
        self.__entries[key] = item
        return True

    def load_csv(self, path: str | Path) -> int:
        """Add valid rows and return the number added; never write the CSV.

        File errors propagate as OSError. Invalid headers or CSV structure
        raise ValueError. Invalid individual rows are warned about and skipped;
        records loaded before a later structural error remain in the schedule.
        """
        added = 0
        with open(path, encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source, strict=True)
            try:
                missing = set(self.REQUIRED_COLUMNS) - set(reader.fieldnames or [])
                if missing:
                    raise ValueError("Missing CSV columns: " + ", ".join(sorted(missing)))
                for row in reader:
                    try:
                        if None in row:
                            raise ValueError("Too many fields in this CSV row.")
                        item = ScheduleItem(
                            subject=row["Subject"], catalog=row["Catalog"], section=row["Section"],
                            component=row["Component"], session=row["Session"],
                            units=int(row["Units"]), tot_enrl=int(row["TotEnrl"]),
                            cap_enrl=int(row["CapEnrl"]), instructor=row["Instructor"])
                        added += self.add_entry(item)
                    except (TypeError, ValueError) as error:
                        self.warnings.append(f"CSV line {reader.line_num}: skipped ({error}).")
            except csv.Error as error:
                raise ValueError(f"Invalid CSV near line {reader.line_num}: {error}") from error
        return added

    @staticmethod
    def _sorted(items) -> list[ScheduleItem]:
        """Return a new list sorted by the complete key and instructor."""
        return sorted(items, key=lambda item: (*item.get_key(), item.instructor.casefold()))

    def all_entries(self) -> list[ScheduleItem]:
        """Return all rows in display order, without exposing the dictionary."""
        return self._sorted(self.__entries.values())
