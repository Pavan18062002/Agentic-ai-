import json


def load_tasks(path: str) -> list[dict]:
    """Load and parse tasks from a JSON file."""
    try:
        with open(path, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"Tasks file not found: '{path}'")
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in file '{path}': {e}")


def count_by_status(tasks: list[dict]) -> dict[str, int]:
    """Return a count of tasks grouped by their status."""
    result: dict[str, int] = {}
    for task in tasks:
        status = task["status"]
        result[status] = result.get(status, 0) + 1
    return result


def total_points(tasks: list[dict], status: str | None = None) -> int:
    """Sum story_points across all tasks, or only those matching a given status."""
    if status is not None:
        tasks = [t for t in tasks if t["status"] == status]
    return sum(t["story_points"] for t in tasks)


def assignee_load(tasks: list[dict]) -> dict[str, int]:
    """Return total open (non-done) story points per assignee, sorted highest first."""
    load: dict[str, int] = {}
    for task in tasks:
        if task["status"] != "done":
            assignee = task["assignee"]
            load[assignee] = load.get(assignee, 0) + task["story_points"]
    return dict(sorted(load.items(), key=lambda x: x[1], reverse=True))


def filter_by_tag(tasks: list[dict], tag: str) -> list[dict]:
    """Return every task whose tags list contains the given tag (case-insensitive)."""
    tag_lower = tag.lower()
    return [t for t in tasks if tag_lower in [tg.lower() for tg in t["tags"]]]
