import json
import pytest
from analytics import load_tasks, count_by_status, total_points, assignee_load, filter_by_tag

# ── Shared test data ───────────────────────────────────────────────────────────

SAMPLE_TASKS = [
    {"id": 1, "title": "Task A", "assignee": "Pavan",  "story_points": 8,  "status": "done",        "tags": ["backend", "auth"]},
    {"id": 2, "title": "Task B", "assignee": "Ravi",   "story_points": 3,  "status": "todo",        "tags": ["frontend"]},
    {"id": 3, "title": "Task C", "assignee": "Sneha",  "story_points": 5,  "status": "todo",        "tags": ["backend", "security"]},
    {"id": 4, "title": "Task D", "assignee": "Pavan",  "story_points": 8,  "status": "in_progress", "tags": ["devops"]},
    {"id": 5, "title": "Task E", "assignee": "Ravi",   "story_points": 13, "status": "blocked",     "tags": ["backend", "auth"]},
    {"id": 6, "title": "Task F", "assignee": "Sneha",  "story_points": 5,  "status": "done",        "tags": ["testing"]},
]

# ── count_by_status ────────────────────────────────────────────────────────────

def test_count_by_status_correct_counts():
    result = count_by_status(SAMPLE_TASKS)
    assert result["done"] == 2
    assert result["todo"] == 2
    assert result["in_progress"] == 1
    assert result["blocked"] == 1

def test_count_by_status_empty_list():
    assert count_by_status([]) == {}

# ── total_points ───────────────────────────────────────────────────────────────

def test_total_points_all():
    assert total_points(SAMPLE_TASKS) == 42  # 8+3+5+8+13+5

def test_total_points_filtered_by_status():
    assert total_points(SAMPLE_TASKS, status="todo") == 8  # 3+5

def test_total_points_no_match_returns_zero():
    assert total_points(SAMPLE_TASKS, status="nonexistent") == 0

# ── assignee_load ──────────────────────────────────────────────────────────────

def test_assignee_load_excludes_done_tasks():
    result = assignee_load(SAMPLE_TASKS)
    # Pavan: Task A(done=excluded) + Task D(in_progress=8) → 8
    # Ravi:  Task B(todo=3) + Task E(blocked=13)            → 16
    # Sneha: Task C(todo=5) + Task F(done=excluded)         → 5
    assert result["Pavan"] == 8
    assert result["Ravi"] == 16
    assert result["Sneha"] == 5

def test_assignee_load_sorted_highest_first():
    result = assignee_load(SAMPLE_TASKS)
    values = list(result.values())
    assert values == sorted(values, reverse=True)

def test_assignee_load_all_done_returns_empty():
    tasks = [{"assignee": "Pavan", "story_points": 5, "status": "done", "tags": []}]
    assert assignee_load(tasks) == {}

# ── filter_by_tag ──────────────────────────────────────────────────────────────

def test_filter_by_tag_returns_correct_tasks():
    result = filter_by_tag(SAMPLE_TASKS, "auth")
    assert len(result) == 2
    titles = [t["title"] for t in result]
    assert "Task A" in titles
    assert "Task E" in titles

def test_filter_by_tag_case_insensitive():
    result_lower = filter_by_tag(SAMPLE_TASKS, "auth")
    result_upper = filter_by_tag(SAMPLE_TASKS, "AUTH")
    result_mixed = filter_by_tag(SAMPLE_TASKS, "Auth")
    assert len(result_lower) == len(result_upper) == len(result_mixed) == 2

def test_filter_by_tag_no_match_returns_empty():
    assert filter_by_tag(SAMPLE_TASKS, "nonexistent") == []

# ── load_tasks ─────────────────────────────────────────────────────────────────

def test_load_tasks_raises_on_missing_file():
    with pytest.raises(FileNotFoundError):
        load_tasks("does_not_exist.json")

def test_load_tasks_raises_on_invalid_json(tmp_path):
    bad_file = tmp_path / "bad.json"
    bad_file.write_text("not valid json {{{")
    with pytest.raises(ValueError):
        load_tasks(str(bad_file))

def test_load_tasks_returns_correct_data(tmp_path):
    valid_file = tmp_path / "tasks.json"
    valid_file.write_text(json.dumps(SAMPLE_TASKS))
    result = load_tasks(str(valid_file))
    assert len(result) == 6
    assert result[0]["title"] == "Task A"
    assert result[0]["status"] == "done"
