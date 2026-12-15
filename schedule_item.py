"""Represent a course section. Author: Emory Bruington."""
from dataclasses import dataclass


def normalize_key(subject: str, catalog: str, section: str) -> tuple[str, str, str]:
    """Return a complete canonical key; require three nonblank strings."""
    parts = (subject, catalog, section)
    if any(not isinstance(value, str) or not value.strip() for value in parts):
        raise ValueError("Subject, catalog and section must be nonblank text.")
    return subject.strip().upper(), catalog.strip(), section.strip().upper()


@dataclass(frozen=True)
class ScheduleItem:
    """One validated section; frozen fields prevent accidental key changes."""
    subject: str
    catalog: str
    section: str
    component: str
    session: str
    units: int
    tot_enrl: int
    cap_enrl: int
    instructor: str

    def __post_init__(self) -> None:
        """Normalize text and reject missing fields or invalid numeric values."""
        for field in ("subject", "catalog", "section", "component", "session", "instructor"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be nonblank text.")
            # Frozen records may be normalized once during construction.
            object.__setattr__(self, field, value.strip())
        subject, catalog, section = normalize_key(self.subject, self.catalog, self.section)
        object.__setattr__(self, "subject", subject)
        object.__setattr__(self, "catalog", catalog)
        object.__setattr__(self, "section", section)
        for field in ("units", "tot_enrl", "cap_enrl"):
            value = getattr(self, field)
            if type(value) is not int or value < 0:
                raise ValueError(f"{field} must be a nonnegative integer.")

    def get_key(self) -> tuple[str, str, str]:
        """Return the normalized (subject, catalog, section) dictionary key."""
        return self.subject, self.catalog, self.section

    def format_row(self) -> str:
        """Return one aligned display row without changing the record."""
        return (f"{self.subject:<7} {self.catalog:<7} {self.section:<8} "
                f"{self.component:<5} {self.session:<7} {self.units:>5} "
                f"{self.tot_enrl:>6} {self.cap_enrl:>6}  {self.instructor}")
