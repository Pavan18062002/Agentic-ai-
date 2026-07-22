import sqlite3
from pathlib import Path

DB_FILE = Path("project_management.db")


def seed_database() -> None:
    conn = sqlite3.connect(str(DB_FILE))
    cursor = conn.cursor()

    cursor.execute("DROP TABLE IF EXISTS team_members")
    cursor.execute("DROP TABLE IF EXISTS tasks")
    cursor.execute("DROP TABLE IF EXISTS incidents")

    cursor.execute(
        """
        CREATE TABLE team_members (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            role TEXT NOT NULL
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE tasks (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            status TEXT NOT NULL,
            blocked TEXT NOT NULL,
            assignee_id INTEGER,
            story_points INTEGER,
            sprint TEXT NOT NULL,
            FOREIGN KEY (assignee_id) REFERENCES team_members(id)
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE incidents (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            severity TEXT NOT NULL,
            status TEXT NOT NULL
        )
        """
    )

    team_members = [
        (1, "Alice", "DevOps Engineer"),
        (2, "Bob", "Backend Developer"),
        (3, "Carol", "QA Lead"),
    ]

    tasks = [
        (1, "Deploy service monitoring", "in progress", "yes", 1, 5, "Sprint 12"),
        (2, "Fix login incident", "open", "no", 2, 3, "Sprint 12"),
        (3, "Write API docs", "blocked", "yes", 2, 2, "Sprint 12"),
        (4, "Refactor monolith module", "in review", "no", 3, 8, "Sprint 12"),
    ]

    incidents = [
        (1, "Login outage on staging", "high", "open"),
        (2, "Monitoring alert storm", "medium", "resolved"),
    ]

    cursor.executemany("INSERT INTO team_members VALUES (?, ?, ?)", team_members)
    cursor.executemany(
        "INSERT INTO tasks VALUES (?, ?, ?, ?, ?, ?, ?)", tasks
    )
    cursor.executemany("INSERT INTO incidents VALUES (?, ?, ?, ?)", incidents)

    conn.commit()
    conn.close()
    print("Seeded project_management.db with sample project data.")


if __name__ == "__main__":
    seed_database()
