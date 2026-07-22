
"""
Quick validation script for Assignment 07 setup.

Run this to verify the project is correctly configured on any system.
"""

import sys
import os
from pathlib import Path
import json


def print_section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


def check_python_version():
    """Verify Python 3.10+"""
    version = sys.version_info
    if version.major >= 3 and version.minor >= 10:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor} - Required: 3.10+")
        return False


def check_files_exist():
    """Check all required files"""
    required_files = [
        "main.py",
        "state.py",
        "incident_01.json",
        "incident_02.json",
        "incident_03.json",
        "requirements.txt",
        ".env.example",
        "README.md",
        "graphs/main_graph.py",
        "graphs/escalation_graph.py",
        "graphs/__init__.py",
        "nodes/classifier.py",
        "nodes/response.py",
        "nodes/log.py",
        "nodes/notification.py",
        "nodes/escalation.py",
        "nodes/__init__.py",
        "utils/incident_loader.py",
        "utils/__init__.py",
    ]

    missing = []
    for file in required_files:
        if not Path(file).exists():
            missing.append(file)

    if missing:
        print(f"❌ Missing files: {missing}")
        return False
    else:
        print(f"✅ All {len(required_files)} required files present")
        return True


def check_incident_files():
    """Verify incident JSON structure"""
    incidents = [
        ("incident_01.json", "critical", 2340),
        ("incident_02.json", "high", 450),
        ("incident_03.json", "low", 210),
    ]

    all_valid = True
    for filename, expected_severity, expected_users in incidents:
        try:
            with open(filename) as f:
                data = json.load(f)

            if data.get("severity") == expected_severity and data.get("affected_users") == expected_users:
                print(f"✅ {filename}: severity={expected_severity}, users={expected_users}")
            else:
                print(f"⚠️  {filename}: unexpected values")
                all_valid = False
        except Exception as e:
            print(f"❌ {filename}: {e}")
            all_valid = False

    return all_valid


def check_dependencies():
    """Check required Python packages"""
    required_packages = {
        "langgraph": ("langgraph", "1.2.9"),
        "openai": ("openai", "2.46"),
        "python-dotenv": ("dotenv", "1.2"),
        "pydantic": ("pydantic", "2.13"),
    }

    all_installed = True
    for package, (import_name, min_version) in required_packages.items():
        try:
            mod = __import__(import_name)
            version = getattr(mod, "__version__", "unknown")
            print(f"✅ {package:20s} {version}")
        except ImportError:
            print(f"❌ {package:20s} NOT INSTALLED")
            all_installed = False

    return all_installed


def check_imports():
    """Test actual imports from project"""
    try:
        from state import IncidentState, Incident
        from graphs.main_graph import build_main_app
        from utils.incident_loader import load_incident_json
        from nodes.classifier import classifier_node
        from nodes.response import response_node
        from nodes.log import log_node
        from nodes.escalation import root_cause_node, remediation_node, pagerduty_node

        print("✅ All project imports successful")
        return True
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False


def test_memory_setup():
    """Test memory directory creation"""
    try:
        memory_dir = Path("memory")
        memory_dir.mkdir(exist_ok=True)
        print(f"✅ Memory directory ready: {memory_dir.resolve()}")
        return True
    except Exception as e:
        print(f"❌ Memory setup failed: {e}")
        return False


def test_graph_compilation():
    """Test that graphs compile without errors"""
    try:
        from graphs.main_graph import build_main_app

        app = build_main_app()
        print(f"✅ Main graph compiled successfully")
        return True
    except Exception as e:
        print(f"❌ Graph compilation failed: {e}")
        return False


def test_single_incident():
    """Test processing one incident"""
    try:
        import os
        from pathlib import Path
        from dotenv import load_dotenv
        from graphs.main_graph import build_main_app
        from utils.incident_loader import load_incident_json

        load_dotenv()

        # Prepare
        thread_id = "test-validation-run"
        config = {"configurable": {"thread_id": thread_id}}

        repo_root = Path(__file__).resolve().parent if Path(__file__).exists() else Path.cwd()
        memory_file = repo_root / "memory" / f"{thread_id}.json"
        if memory_file.exists():
            memory_file.unlink()

        app = build_main_app()
        incident = load_incident_json(str(repo_root / "incident_01.json"))

        # Run
        payload = app.invoke({"incident": incident}, config=config)

        # Verify
        has_root_cause = "root_cause" in payload
        has_remediation = "remediation_steps" in payload
        has_pagerduty = "pagerduty_alert" in payload
        has_notification = "notification_summary" in payload

        if all([has_root_cause, has_remediation, has_pagerduty, has_notification]):
            print(f"✅ INC-001 processing successful")
            print(f"   - Root cause: Present")
            print(f"   - Remediation: {len(payload['remediation_steps'].split(chr(10)))} steps")
            print(f"   - PagerDuty: {payload['pagerduty_alert'][:50]}...")
            return True
        else:
            print(f"❌ INC-001 missing output keys")
            return False
    except Exception as e:
        print(f"❌ INC-001 processing failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print_section("ASSIGNMENT 07 - SYSTEM VALIDATION")

    results = []

    # Run all checks
    print_section("1. Python Version Check")
    results.append(("Python Version", check_python_version()))

    print_section("2. Files Existence Check")
    results.append(("Files Present", check_files_exist()))

    print_section("3. Incident Files Validation")
    results.append(("Incident Files", check_incident_files()))

    print_section("4. Dependencies Check")
    results.append(("Dependencies", check_dependencies()))

    print_section("5. Project Imports Check")
    results.append(("Imports", check_imports()))

    print_section("6. Memory Setup Check")
    results.append(("Memory Dir", test_memory_setup()))

    print_section("7. Graph Compilation Check")
    results.append(("Graph Build", test_graph_compilation()))

    print_section("8. Single Incident Test")
    results.append(("Incident Test", test_single_incident()))

    # Summary
    print_section("VALIDATION SUMMARY")

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for check_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}  {check_name}")

    print(f"\nTotal: {passed}/{total} checks passed")

    if passed == total:
        print("\n🎉 System is ready! Run: python main.py")
        return 0
    else:
        print(f"\n⚠️  {total - passed} check(s) failed. See details above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
