"""Load and query a read-only schedule using interchangeable tree maps."""
import csv
from pathlib import Path
from schedule_item import ScheduleItem, normalize_key
from search_trees import BSTMap, AVLTreeMap


class Schedule:
    """Store one ScheduleItem per normalized key in the chosen tree map.

    Malformed rows and later repeated keys are reported and skipped, as in
    the dictionary project. Missing files, headers and invalid CSV structure
    stop loading. The supplied CSV is never written.
    """
    REQUIRED_COLUMNS = ("Subject", "Catalog", "Section", "Component", "Session",
                        "Units", "TotEnrl", "CapEnrl", "Instructor")

    def __init__(self, backend: str = "BST") -> None:
        if not isinstance(backend, str) or backend.strip().upper() not in ("BST", "AVL"):
            raise ValueError("Backend must be BST or AVL.")
        self.backend = backend.strip().upper()
        self.__entries = BSTMap() if self.backend == "BST" else AVLTreeMap()
        self.warnings: list[str] = []
        self.rows_read = 0

    def add_entry(self, item: ScheduleItem) -> bool:
        """Keep the first valid record for a key; warn on later duplicates."""
        if not isinstance(item, ScheduleItem):
            raise TypeError("A schedule entry must be a ScheduleItem.")
        key = item.get_key()
        # The map's insert updates an existing key, but the schedule retains
        # its earlier first-record policy by checking before insertion.
        if self.__entries.search(key) is not None:
            self.warnings.append(f"Duplicate key {key}: later record skipped.")
            return False
        self.__entries.insert(key, item)
        return True

    def load_csv(self, path: str | Path) -> int:
        """Add valid rows in input order and return the number added."""
        added = 0
        with open(path, encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source, strict=True)
            try:
                missing = set(self.REQUIRED_COLUMNS) - set(reader.fieldnames or [])
                if missing:
                    raise ValueError("Missing CSV columns: " + ", ".join(sorted(missing)))
                for row in reader:
                    self.rows_read += 1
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

    def all_entries(self) -> list[ScheduleItem]:
        """Return a new list in composite-key order using inorder traversal."""
        return [item for _, item in self.__entries.inorder_items()]

    def get_section(self, subject: str, catalog: str, section: str) -> ScheduleItem | None:
        """Find one complete normalized key with the tree's search method."""
        return self.__entries.search(normalize_key(subject, catalog, section))

    def height(self) -> int:
        """Return the active map's structural height in edges."""
        return self.__entries.height()

    @staticmethod
    def _criterion(value: str | None) -> str:
        """Treat None or whitespace as omitted; reject nontext criteria."""
        if value is None:
            return ""
        if not isinstance(value, str):
            raise ValueError("Search criteria must be text.")
        return value.strip()

    def search(self, subject: str | None = None, catalog: str | None = None,
               section: str | None = None, instructor: str | None = None) -> list[ScheduleItem]:
        """Return key-ordered records satisfying every supplied criterion.

        A complete key uses direct lookup. Partial and surname searches
        filter records visited by inorder traversal. Surnames are exact and
        case-insensitive; all-blank requests are rejected.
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
            candidates = (item for _, item in self.__entries.inorder_items())
        return [item for item in candidates
                if (not subject or item.subject == subject)
                and (not catalog or item.catalog == catalog)
                and (not section or item.section == section)
                and (not surname or item.instructor.split(",", 1)[0].strip().casefold() == surname)]
