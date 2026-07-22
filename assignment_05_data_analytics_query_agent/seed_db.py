import sqlite3
import os

DB_PATH = "analytics.db"


def create_tables(cursor: sqlite3.Cursor) -> None:
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            status TEXT CHECK(status IN ('planning','active','on_hold','completed','cancelled')),
            priority TEXT CHECK(priority IN ('low','medium','high','critical')),
            start_date DATE,
            due_date DATE,
            team_lead TEXT,
            budget_usd INTEGER
        );

        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER REFERENCES projects(id),
            title TEXT NOT NULL,
            status TEXT CHECK(status IN ('todo','in_progress','review','done','blocked')),
            assignee TEXT,
            story_points INTEGER,
            due_date DATE
        );

        CREATE TABLE IF NOT EXISTS team_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            role TEXT,
            department TEXT,
            email TEXT UNIQUE,
            hourly_rate INTEGER,
            skills TEXT
        );

        CREATE TABLE IF NOT EXISTS incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            severity TEXT CHECK(severity IN ('critical','high','medium','low')),
            project_id INTEGER REFERENCES projects(id),
            reporter TEXT,
            assigned_to TEXT,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)


def seed_projects(cursor: sqlite3.Cursor) -> None:
    projects = [
        ("Phoenix Platform Rewrite", "active",    "critical", "2024-01-10", "2024-08-30", "Alice Monroe", 250000),
        ("Customer Portal v2",       "active",    "high",     "2024-03-01", "2024-07-15", "Bob Chen",     120000),
        ("Data Warehouse Migration", "planning",  "medium",   "2024-06-01", "2024-12-01", "Carol Smith",   80000),
    ]
    cursor.executemany(
        "INSERT INTO projects (name, status, priority, start_date, due_date, team_lead, budget_usd) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        projects
    )


def seed_team_members(cursor: sqlite3.Cursor) -> None:
    members = [
        ("Alice Monroe", "Tech Lead",        "Engineering", "alice@company.com",   95, "Python, Kubernetes, System Design"),
        ("Bob Chen",     "Senior Engineer",  "Engineering", "bob@company.com",     85, "Java, React, PostgreSQL"),
        ("Carol Smith",  "Data Engineer",    "Data",        "carol@company.com",   80, "SQL, Spark, Airflow"),
        ("David Lee",    "Product Manager",  "Product",     "david@company.com",   90, "Roadmapping, JIRA, Stakeholder Mgmt"),
    ]
    cursor.executemany(
        "INSERT INTO team_members (name, role, department, email, hourly_rate, skills) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        members
    )


def seed_tasks(cursor: sqlite3.Cursor) -> None:
    # 8 tasks with mixed statuses across projects
    tasks = [
        (1, "Set up CI/CD pipeline",         "done",        "Alice Monroe", 5, "2024-02-15"),
        (1, "Migrate authentication service", "in_progress", "Bob Chen",    8, "2024-05-20"),
        (1, "Write API documentation",        "blocked",     "Alice Monroe", 3, "2024-04-30"),
        (1, "Performance load testing",       "blocked",     "Bob Chen",    5, "2024-06-10"),
        (2, "Design new dashboard UI",        "review",      "Carol Smith", 5, "2024-04-15"),
        (2, "Implement OAuth login",          "in_progress", "Bob Chen",    8, "2024-05-01"),
        (3, "Define data model",              "todo",        "Carol Smith", 3, "2024-07-01"),
        (3, "Provision staging environment",  "todo",        "David Lee",   2, "2024-07-15"),
    ]
    cursor.executemany(
        "INSERT INTO tasks (project_id, title, status, assignee, story_points, due_date) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        tasks
    )


def seed_incidents(cursor: sqlite3.Cursor) -> None:
    # 3 incidents: 1 critical, 1 high, 1 low
    incidents = [
        ("Production DB connection pool exhausted", "critical", 1,
         "Alice Monroe", "Bob Chen",
         "Connection pool maxed out under load; service returning 503s."),
        ("Dashboard charts not rendering in Safari", "high", 2,
         "David Lee", "Carol Smith",
         "Chart.js version mismatch causes blank panels on Safari 17."),
        ("Typo in onboarding email template", "low", 2,
         "David Lee", "David Lee",
         "Minor copy error in welcome email subject line."),
    ]
    cursor.executemany(
        "INSERT INTO incidents (title, severity, project_id, reporter, assigned_to, description) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        incidents
    )


def verify(cursor: sqlite3.Cursor) -> None:
    checks = {
        "projects":     "SELECT COUNT(*) FROM projects",
        "tasks":        "SELECT COUNT(*) FROM tasks",
        "team_members": "SELECT COUNT(*) FROM team_members",
        "incidents":    "SELECT COUNT(*) FROM incidents",
    }
    print("\n── Verification ──────────────────────────")
    for table, query in checks.items():
        count = cursor.execute(query).fetchone()[0]
        print(f"  {table:<15} → {count} rows")
    print("──────────────────────────────────────────\n")


def main() -> None:
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"Removed existing {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    create_tables(cursor)
    seed_projects(cursor)
    seed_team_members(cursor)
    seed_tasks(cursor)
    seed_incidents(cursor)
    conn.commit()

    verify(cursor)
    conn.close()
    print(f"✅ Database ready → {DB_PATH}")


if __name__ == "__main__":
    main()
