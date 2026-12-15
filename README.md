# Course Schedule System

Read-only course-section lookup using a composite-key dictionary.

Development plan: define the ScheduleItem record, validate CSV rows into a
Schedule, add exact and filtered queries, then build the menu. Test each stage
with controlled records before checking the supplied CSV and console interaction.

Run the finished menu with `python main.py` and tests with
`python -m unittest discover -s tests -v` from this folder.
