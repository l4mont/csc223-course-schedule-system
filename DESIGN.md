# Design and pseudocode

ScheduleItem stores the nine required fields. Its normalized tuple key preserves
subject, catalog and section roles. Schedule maps each key to one immutable
record; a frozen dataclass prevents accidental mutation after insertion.

LOAD(path):
1. Open UTF-8-sig CSV with newline="" and DictReader.
2. Verify required headers before reading records.
3. For each row, validate required text and convert three numeric fields.
4. Build ScheduleItem; normalize its three-part tuple key.
5. If the key exists, warn and keep the earlier entry.
6. Otherwise store key -> item; warn and skip malformed rows.

SEARCH(optional criteria):
1. Strip all supplied text; uppercase subject/section, casefold surname.
2. Reject an all-blank request.
3. If all key parts are given, use dict.get to obtain at most one candidate.
4. Otherwise scan the dictionary values.
5. Keep candidates satisfying every supplied criterion, including exact surname.
6. Sort matches by subject, catalog, section and instructor for display.

Full-key retrieval is average O(1). Filtering is O(N) plus O(r log r) result
sorting. CSV loading and storage are expected O(N); no secondary index is needed
for this small read-only schedule. A repeated logical key is invalid input,
not a dictionary hash collision. The source CSV is never written.
