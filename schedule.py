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
                        stored = self.add_entry(item)
                        added += stored
                        if not stored:
                            self.warnings[-1] = f"CSV line {reader.line_num}: {self.warnings[-1]}"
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

    def get_section(self, subject: str, catalog: str, section: str) -> ScheduleItem | None:
        """Retrieve one complete normalized key in average O(1), or return None."""
        return self.__entries.get(normalize_key(subject, catalog, section))

    @staticmethod
    def _criterion(value: str | None) -> str:
        """Treat None or whitespace as an omitted criterion; reject other types."""
        if value is None:
            return ""
        if not isinstance(value, str):
            raise ValueError("Search criteria must be text.")
        return value.strip()

    def search(self, subject: str | None = None, catalog: str | None = None,
               section: str | None = None, instructor: str | None = None) -> list[ScheduleItem]:
        """Return sorted records matching every nonblank criterion exactly.

        Instructor matches only the case-insensitive surname before the first
        comma. Reject an all-blank request. A complete key narrows candidates
        by direct lookup; partial and surname searches scan stored records.
        """
        subject = self._criterion(subject).upper()
        catalog = self._criterion(catalog)
        section = self._criterion(section).upper()
        surname = self._criterion(instructor).casefold()
        if not any((subject, catalog, section, surname)):
            raise ValueError("Enter at least one search field.")
        if subject and catalog and section:
            item = self.get_section(subject, catalog, section)
            candidates = [] if item is None else [item]
        else:
            candidates = self.__entries.values()
        matches = [item for item in candidates
                   if (not subject or item.subject == subject)
                   and (not catalog or item.catalog == catalog)
                   and (not section or item.section == section)
                   and (not surname or item.instructor.split(",", 1)[0].strip().casefold() == surname)]
        return self._sorted(matches)
