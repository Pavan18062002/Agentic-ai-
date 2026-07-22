import os
from pathlib import Path

from dotenv import load_dotenv
from incident_handler import build_main_app, load_incident_json


def main() -> None:
    load_dotenv()
    thread_id = os.getenv("THREAD_ID", "shift-2024-11-15")
    config = {"configurable": {"thread_id": thread_id}}
    app = build_main_app()
    repo_root = Path(__file__).resolve().parent
    memory_file = repo_root / "memory" / "shift-2024-11-15.json"
    if memory_file.exists():
        memory_file.unlink()
    incident_files = [
        repo_root / "incident_01.json",
        repo_root / "incident_02.json",
        repo_root / "incident_03.json",
    ]

    for incident_file in incident_files:
        print("\n" + "=" * 60)
        print(f"Processing {incident_file.name}")
        incident = load_incident_json(str(incident_file))
        payload = app.run(incident, config)
        print("Action node output:")
        if "response_plan" in payload:
            print(payload["response_plan"])
        elif "log_message" in payload:
            print(payload["log_message"])
        elif payload.get("current_path") == "escalation":
            escalation = payload["escalation_result"]
            for idx, message in enumerate(escalation["messages"], start=1):
                print(f"Escalation message {idx}: {message}")
        print("Output summary:")
        print(payload["notification_summary"])
        print("Incident history:")
        for entry in payload["state"]["incident_history"]:
            print(f"- {entry}")


if __name__ == "__main__":
    main()
