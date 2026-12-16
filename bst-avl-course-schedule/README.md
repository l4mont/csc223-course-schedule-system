# CSC 223 - Course Schedule with BST and AVL Trees

This project refactors the earlier read-only course schedule from a dictionary
into two interchangeable tree maps, using the instructor-supplied BSTMap and
AVLTreeMap. Only their two public recursive `height()` methods were completed.
The ScheduleItem model is reused without changes; each comparable key is the
three-string tuple `(subject, catalog, section)`. Catalog and section remain
text, preserving leading zeros. Both backends load the supplied CSV in its
original order; the first valid record for a repeated key is retained, with a
warning, as in the dictionary project. The source CSV is preserved byte for byte.

## Run and test

Use Python 3.10 or newer (no third-party packages). From this project folder:

    python main.py
    python -m unittest discover -v

Open `CourseScheduleTrees.pyproj` in Visual Studio with Python support; `main.py`
is the startup file. An alternate CSV path may be supplied as the first command
line argument. The default CSV is located beside `main.py`.

The menu starts with BST. Options 1-5 keep the original listing, exact-key,
partial-key, surname, and combined searches. Option 6 selects BST or AVL;
option 7 displays the active structural height in edges; option 0 exits.
Full-key lookups use `search(key)`, and partial searches filter `inorder_items()`.
The two structures expose the same operations; raw `insert` updates an existing
key, while the wrapper intentionally rejects later duplicate CSV records.

## Measured results and evidence

The original CSV has 521 data rows, including 12 later duplicate-key rows.
Both maps store 509 unique keys. The ordinary BST height is 508 edges and the
AVL height is 8 edges. These are structural measurements, not runtime benchmarks.
See `evidence/unit-tests.txt`, `evidence/menu-verification.txt`, and
`evidence/full-data-check.txt` for test evidence. The Visual Studio project
configuration was checked, but the Windows IDE GUI was not launched in this
Linux environment. ChatGPT assisted with implementation, testing, and the
report; the student should review the code and reproduce the tests.
