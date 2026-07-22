import os
import json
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

# Process all three incidents
for idx, filename in enumerate(["incident_01.json", "incident_02.json", "incident_03.json"], 1):
    incident = load_incident_json(str(repo_root / filename))
    payload = app.invoke({"incident": incident}, config=config)
    
    print(f"\n{'='*60}")
    print(f"INC-00{idx}")
    print(f"{'='*60}")
    
    # Print all keys in payload
    print("Payload keys:", sorted([k for k in payload.keys() if not k.startswith('_')]))
    
    # Print the actual values
    print(f"Severity: {incident['severity']}")
    print(f"Current path: {payload.get('current_path')}")
    print(f"Has response_plan: {'response_plan' in payload}")
    print(f"Has log_message: {'log_message' in payload}")
    print(f"Has root_cause: {'root_cause' in payload}")
    
    if 'response_plan' in payload:
        print(f"\nresponse_plan (first 100 chars): {str(payload['response_plan'])[:100]}")
    if 'log_message' in payload:
        print(f"\nlog_message: {payload['log_message']}")
    if 'notification_summary' in payload:
        print(f"\nnotification_summary: {payload['notification_summary']}")
