import sys
from analytics import load_tasks, count_by_status, total_points, assignee_load, filter_by_tag

TASKS_FILE = "tasks.json"

USAGE = """Usage: python toolkit.py <command> [args]

Commands:
  summary              Show count of tasks per status
  points [status]      Show total story points (optionally filtered by status)
  load [assignee]      Show open story points per assignee (optionally filter by assignee)
  tag <name>           List all tasks with the given tag
"""


def main() -> None:
    """Entry point for the Data Toolkit CLI."""
    if len(sys.argv) < 2:
        print(USAGE)
        sys.exit(1)

    command = sys.argv[1]

    try:
        tasks = load_tasks(TASKS_FILE)
    except FileNotFoundError as e:
        print(f"Error: {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)

    if command == "summary":
        counts = count_by_status(tasks)
        print("Task Summary:")
        for status, count in counts.items():
            print(f"  {status}: {count} task(s)")

    elif command == "points":
        status = sys.argv[2] if len(sys.argv) > 2 else None
        total = total_points(tasks, status)
        label = f"with status '{status}'" if status else "across all tasks"
        print(f"Total story points {label}: {total}")

    elif command == "load":
        assignee_filter = sys.argv[2] if len(sys.argv) > 2 else None
        loads = assignee_load(tasks)
        if assignee_filter:
            loads = {k: v for k, v in loads.items() if k.lower() == assignee_filter.lower()}
            if not loads:
                print(f"No open tasks found for assignee '{assignee_filter}'")
                sys.exit(0)
        print("Assignee Load (open story points):")
        for assignee, points in loads.items():
            print(f"  {assignee}: {points} point(s)")

    elif command == "tag":
        if len(sys.argv) < 3:
            print("Error: 'tag' command requires a tag name.")
            print("Usage: python toolkit.py tag <name>")
            sys.exit(1)
        tag = sys.argv[2]
        filtered = filter_by_tag(tasks, tag)
        if not filtered:
            print(f"No tasks found with tag '{tag}'")
        else:
            print(f"Tasks with tag '{tag}':")
            for t in filtered:
                print(f"  [{t['status']}] {t['title']} (assignee: {t['assignee']}, points: {t['story_points']})")

    else:
        print(f"Error: Unknown command '{command}'")
        print(USAGE)
        sys.exit(1)


if __name__ == "__main__":
    main()
