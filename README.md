# Course Schedule System

A read-only menu for the supplied Summer 2022 schedule. Each normalized
(subject, catalog, section) tuple maps to one frozen ScheduleItem.

## Run

Use Python 3.14; no external packages are needed. From this folder:

    python main.py
    python -m unittest discover -s tests -v

Open CourseSchedule.pyproj in Microsoft Visual Studio 2026 with Python support.
main.py is the startup file. An alternate CSV can be supplied as the first
command-line argument. Default data is located beside main.py, so IDE working
directory differences do not break loading.

## Search and validation

Subject and section use strip/upper; catalog remains stripped text. Instructor
searches match the exact case-insensitive surname before the first comma.
Blank optional criteria are omitted, but an entirely blank request is rejected.
Full keys use direct dictionary lookup. Partial and instructor queries scan and
filter; displayed results are sorted by subject, catalog, section and instructor.

Malformed rows and later duplicate keys are warned about and skipped; the first
valid record for a key remains. Missing files, required headers, or broken CSV
structure stop loading with a friendly message. The CSV is never written.
The source data is preserved byte for byte, including its UTF-8 BOM.

## Modules and evidence

- schedule_item.py: nine-field record, normalization and display formatting.
- schedule.py: private dictionary, loading, exact retrieval and filters.
- main.py: menu prompts, result display and expected error handling.
- tests/test_schedule.py: 35 controlled-data, menu and supplied-data tests.
- DESIGN.md: design choices, pseudocode and expected complexity.
- evidence/: actual unittest output, two recorded stdin-driven console sessions,
  full-data checks, debugging notes and Visual Studio startup verification.

Average full-key retrieval is O(1). Filtering is O(N) plus O(r log r) sorting.
Loading and dictionary storage are expected O(N). All development is on main.
