# Assignment 01 — Data Toolkit CLI

A command-line toolkit that loads sprint task data from a JSON file and answers common questions about it.

## Setup

```bash
# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate        # Windows

# Install dependencies
pip install -r requirements.txt
```

## Run Commands

### 1. summary — Count tasks per status

```bash
python toolkit.py summary
```

**Output:**
```
Task Summary:
  done: 4 task(s)
  todo: 8 task(s)
  in_progress: 4 task(s)
  blocked: 3 task(s)
```

---

### 2. points — Total story points (all or filtered by status)

```bash
python toolkit.py points
```

**Output:**
```
Total story points across all tasks: 116
```

```bash
python toolkit.py points done
```

**Output:**
```
Total story points with status 'done': 19
```

---

### 3. load — Open story points per assignee

```bash
python toolkit.py load
```

**Output:**
```
Assignee Load (open story points):
  Pavan: 34 point(s)
  Sai: 19 point(s)
  Leena: 18 point(s)
  Mohan: 13 point(s)
  Vinutha: 13 point(s)
```

```bash
python toolkit.py load Pavan
```

**Output:**
```
Assignee Load (open story points):
  Pavan: 34 point(s)
```

---

### 4. tag — List tasks by tag (case-insensitive)

```bash
python toolkit.py tag auth
```

**Output:**
```
Tasks with tag 'auth':
  [todo] Fix login redirect bug (assignee: Sai, points: 3)
  [in_progress] Implement JWT authentication (assignee: Pavan, points: 8)
  [todo] Write unit tests for auth module (assignee: Pavan, points: 5)
  [in_progress] Implement password reset flow (assignee: Sai, points: 5)
```

---

## Error Handling

```bash
# No command → usage message + exit code 1
python toolkit.py

# Unknown command → clear message + exit code 1
python toolkit.py unknowncmd

# Missing required arg → clear message + exit code 1
python toolkit.py tag
```

---

## Run Tests

```bash
python -m pytest tests/ -v
```

**Output:**
```
14 passed in 0.22s
```
