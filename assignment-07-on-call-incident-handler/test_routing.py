import os
from pathlib import Path
from dotenv import load_dotenv
from graphs.main_graph import build_main_app
from utils.incident_loader import load_incident_json

load_dotenv()
thread_id = os.getenv("THREAD_ID", "shift-2024-11-15")
config = {"configurable": {"thread_id": thread_id}}

repo_root = Path(__file__).resolve().parent
memory_file = repo_root / "memory" / f"{thread_id}.json"
if memory_file.exists():
    memory_file.unlink()

app = build_main_app()

# Test INC-003 routing
incident_03 = load_incident_json(str(repo_root / "incident_03.json"))
print(f"INC-003 severity: {incident_03['severity']}")

payload = app.invoke({"incident": incident_03}, config=config)

print("\nPayload keys:", list(payload.keys()))
print(f"current_path: {payload.get('current_path')}")
print(f"response_plan: {payload.get('response_plan')}")
print(f"log_message: {payload.get('log_message')}")
print(f"root_cause: {payload.get('root_cause')}")
print(f"notification_summary: {payload.get('notification_summary')}")
