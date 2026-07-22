from __future__ import annotations

from pathlib import Path

# Ensure required artifacts are available
if __name__ == "__main__":

    # ---------------------------------------------------------
    # Step 1: Build FAISS index if it does not already exist
    # ---------------------------------------------------------
    if not Path("faiss_index").exists():
        print("FAISS index not found; building...")
        from scripts.rebuild_faiss import rebuild_index

        rebuild_index()

    # ---------------------------------------------------------
    # Step 2: Seed SQLite database if it does not already exist
    # ---------------------------------------------------------
    if not Path("project_management.db").exists():
        print("project_management.db not found; seeding database...")
        from scripts.seed_db import seed_database

        seed_database()

    # ---------------------------------------------------------
    # Step 3: Run the required 4-query capstone test session
    # ---------------------------------------------------------
    from mcp_server import run_sample_session

    results = run_sample_session()

    print("\n")
    print("=" * 70)
    print("UNIFIED ENGINEERING ASSISTANT - CAPSTONE TEST SESSION")
    print("=" * 70)

    for index, item in enumerate(results, start=1):
        print("\n" + "=" * 70)
        print(f"QUERY {index}:")
        print(item["query"])

        print(f"\nDECISION ROUTE: {item['route']}")

        print("\nRESULT:")
        print(item["result"])

    print("\n" + "=" * 70)
    print("TEST SESSION COMPLETE")
    print("=" * 70)