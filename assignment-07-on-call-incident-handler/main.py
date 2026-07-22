import os
from pathlib import Path

from dotenv import load_dotenv

from graphs.main_graph import build_main_app
from utils.incident_loader import load_incident_json


def main() -> None:
    load_dotenv()
    thread_id = os.getenv("THREAD_ID", "shift-2024-11-15")
    openai_api_key = os.getenv("OPENAI_API_KEY")
    config = {"configurable": {"thread_id": thread_id}}
    if openai_api_key:
        config["configurable"]["OPENAI_API_KEY"] = openai_api_key

    repo_root = Path(__file__).resolve().parent
    memory_file = repo_root / "memory" / f"{thread_id}.json"
    if memory_file.exists():
        memory_file.unlink()

    app = build_main_app()
    incident_files = [
        repo_root / "incident_01.json",
        repo_root / "incident_02.json",
        repo_root / "incident_03.json",
    ]

    for incident_file in incident_files:
        print("\n" + "=" * 60)
        print(f"Processing {incident_file.name}")
        incident = load_incident_json(str(incident_file))
        payload = app.invoke({"incident": incident}, config=config)

        print("Action node output:")
        current_path = payload.get("current_path", "")
        if current_path == "escalation":
            print(payload["root_cause"])
            print(payload["remediation_steps"])
            print(payload["pagerduty_alert"])
        elif current_path == "response":
            print(payload["response_plan"])
        elif current_path == "monitor":
            print(payload["log_message"])

        print("Output summary:")
        print(payload["notification_summary"])
        print("Incident history:")
        for entry in payload.get("incident_history", []):
            print(f"- {entry}")


if __name__ == "__main__":
    main()
