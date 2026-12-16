"""Run the read-only Course Schedule menu using BST and AVL backends."""
from pathlib import Path
import sys
from schedule import Schedule
from schedule_item import ScheduleItem

MENU = """COURSE SCHEDULE SYSTEM
1. Display the full schedule
2. Find a course section by full key
3. Search by any combination of key fields
4. Search by instructor surname
5. Search by key fields AND instructor surname
6. Select BST or AVL backend
7. Display the active tree height
0. Exit"""
HEADER = (f"{'Subject':<7} {'Catalog':<7} {'Section':<8} {'Type':<5} {'Session':<7} "
          f"{'Units':>5} {'Enroll':>6} {'Cap':>6}  Instructor")


def display_results(items: list[ScheduleItem]) -> None:
    """Display a consistent header, ordered records and the result count."""
    print(HEADER)
    print("-" * len(HEADER))
    for item in items:
        print(item.format_row())
    if not items:
        print("No matching courses found.")
    print(f"Total results: {len(items)}")


def run_menu(bst: Schedule, avl: Schedule) -> None:
    """Use the same commands for either loaded backend; start with BST."""
    schedule = bst
    while True:
        print("\n" + MENU)
        print(f"Active backend: {schedule.backend}")
        try:
            choice = input("Choice: ").strip()
            if choice == "0":
                print("Goodbye.")
                return
            if choice == "6":
                backend = input("Select backend (1=BST, 2=AVL): ").strip().upper()
                if backend in ("1", "BST"):
                    schedule = bst
                elif backend in ("2", "AVL"):
                    schedule = avl
                else:
                    print("Invalid backend. Choose BST or AVL.")
                    continue
                print(f"Active backend: {schedule.backend}")
                continue
            if choice == "7":
                print(f"{schedule.backend} tree height: {schedule.height()} edges")
                continue
            if choice == "1":
                rows = schedule.all_entries()
            elif choice == "2":
                item = schedule.get_section(input("Subject: "), input("Catalog: "), input("Section: "))
                rows = [] if item is None else [item]
            elif choice in ("3", "5"):
                print("Leave irrelevant fields blank; enter at least one criterion.")
                subject = input("Subject: ")
                catalog = input("Catalog: ")
                section = input("Section: ")
                surname = input("Instructor surname: ") if choice == "5" else None
                rows = schedule.search(subject, catalog, section, surname)
            elif choice == "4":
                rows = schedule.search(instructor=input("Instructor surname: "))
            else:
                print("Invalid selection. Choose 0 through 7.")
                continue
            display_results(rows)
        except ValueError as error:
            print(f"Input error: {error}")
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            return


def main(path: str | Path | None = None) -> int:
    """Load the same CSV in the same order into both maps, then start the menu."""
    csv_path = Path(path) if path is not None else Path(__file__).with_name("courses_2023.csv")
    bst, avl = Schedule("BST"), Schedule("AVL")
    try:
        count = bst.load_csv(csv_path)
        avl.load_csv(csv_path)
    except OSError as error:
        print(f"Cannot open {csv_path.name}: {error.strerror or 'file error'}.")
        return 1
    except ValueError as error:
        print(f"Cannot load {csv_path.name}: {error}")
        return 1
    print(f"Read {bst.rows_read} CSV rows; loaded {count} unique course sections into BST and AVL.")
    # Both loads follow the same policy; report shared input warnings once.
    for warning in bst.warnings:
        print(f"Warning: {warning}")
    run_menu(bst, avl)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else None))
