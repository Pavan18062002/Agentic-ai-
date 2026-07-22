# Assignment 07 — Setup & Testing Guide

This guide shows you how to set up and run the On-Call Incident Handler assessment on any system.

---

## **System Requirements**

- **OS:** Windows, macOS, or Linux
- **Python:** 3.10 or higher (3.12 recommended)
- **Git:** For cloning the repository (optional)
- **RAM:** 1 GB minimum
- **Disk Space:** ~500 MB (for venv + dependencies)

---

## **Step 1: Clone or Copy the Project**

### Option A: Clone from Git
```bash
git clone <repository-url>
cd assignment-07-on-call-incident-handler
```

### Option B: Copy Files Manually
Copy the entire project folder to your desired location.

**Files needed:**
```
assignment-07-on-call-incident-handler/
├── incident_01.json         ← Must be present
├── incident_02.json         ← Must be present
├── incident_03.json         ← Must be present
├── main.py                  ← Main entry point
├── state.py                 ← State definitions
├── graphs/
│   ├── main_graph.py
│   ├── escalation_graph.py
│   └── __init__.py
├── nodes/
│   ├── classifier.py
│   ├── response.py
│   ├── log.py
│   ├── notification.py
│   ├── escalation.py
│   └── __init__.py
├── utils/
│   ├── incident_loader.py
│   └── __init__.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## **Step 2: Create Virtual Environment**

### On Windows (PowerShell):
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### On macOS/Linux (Bash/Zsh):
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Verify activation:**
```bash
# Should show path to your venv Python
which python    # macOS/Linux
where python    # Windows PowerShell
```

---

## **Step 3: Install Dependencies**

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Expected output:**
```
Successfully installed langgraph-1.2.9 openai-2.46.0 python-dotenv-1.2.2 ... [40+ packages]
```

**Verify installation:**
```bash
python -c "import langgraph; print(f'LangGraph version: {langgraph.__version__}')"
```

---

## **Step 4: Configure Environment (Optional)**

### Create `.env` file from template:

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**macOS/Linux:**
```bash
cp .env.example .env
```

### Edit `.env` (optional - OpenAI key only needed if using LLM nodes):

```bash
# .env
OPENAI_API_KEY=sk-xxxxxxxxxxxx    # Optional: only if using OpenAI
THREAD_ID=shift-2024-11-15         # Leave as default or customize
```

**Note:** The assessment runs fine without OPENAI_API_KEY since it uses deterministic outputs.

---

## **Step 5: Verify Project Structure**

```bash
# Check all required files exist
python -c "
import os
from pathlib import Path

required_files = [
    'main.py',
    'state.py',
    'incident_01.json',
    'incident_02.json',
    'incident_03.json',
    'requirements.txt',
    'graphs/main_graph.py',
    'graphs/escalation_graph.py',
    'nodes/classifier.py',
    'nodes/response.py',
    'nodes/log.py',
    'nodes/notification.py',
    'nodes/escalation.py',
    'utils/incident_loader.py',
]

missing = []
for file in required_files:
    if not Path(file).exists():
        missing.append(file)

if missing:
    print(f'❌ Missing files: {missing}')
else:
    print('✅ All required files present')
"
```

---

## **Step 6: Run the Assessment**

### Quick Test (New Refactored Structure):
```bash
python main.py
```

### Original Implementation (Single-file):
```bash
python run_incidents.py
```

### Expected Output:

```
============================================================
Processing incident_01.json
Action node output:
Most likely cause: The payment-gateway database connection pool has been exhausted under high demand.
Evidence:
- Affected users count is 2340, signaling a broad outage.
- Error type is DB connection pool exhausted, which points to a payment-gateway-layer issue.
- Region is ap-south-1, so the incident scope is localized to ap-south-1.
Step 1 (5 min): Check payment-gateway DB pool limits in ap-south-1 — run: psql -c "SELECT count(*) FROM pg_stat_activity;" on the primary node.
Step 2 (10 min): Restart the payment-gateway worker pool and clear stale connections in ap-south-1.
Step 3 (15 min): Increase the DB connection pool threshold for payment-gateway if the current limit is saturated.
Step 4 (20 min): Validate service config and deploy the corrected connection pool settings to payment-gateway in ap-south-1.
Step 5 (30 min): Monitor the pool utilization for 15 minutes and confirm recovery before closing the ticket.
  PAGERDUTY ALERT | Incident: INC-001 | Severity: CRITICAL | Service: payment-gateway | Assigned to: Alex | Runbook: https://runbooks.internal/payment-gateway/p0
Output summary:
Critical incident escalated into the sub-graph and pager duty has been notified. The on-call team is now handling INC-001 for payment-gateway in priority mode.
Incident history:
- INC-001: payment-gateway — DB connection pool exhausted (2340 users affected)

============================================================
Processing incident_02.json
Action node output:
Step 1 (15 min): Roll back the key rotation job and restart the user-auth service. Step 2 (30 min): Re-run key rotation using the verified config from last successful deployment. Step 3 (45 min): Validate JWT sign and verify across all active sessions. Estimated time to resolution: 1 hour.
Output summary:
High-severity incident has a direct response plan with three immediate steps. The plan for INC-002 is ready for execution and estimated resolution is under one hour.
Incident history:
- INC-001: payment-gateway — DB connection pool exhausted (2340 users affected)
- INC-002: user-auth — JWT key rotation failed (450 users affected)

============================================================
Processing incident_03.json
Action node output:
INC-003 logged for monitoring. No immediate action required. Added to watch list: payment-gateway Elevated 503 rate post-recovery. Note: This is the second payment-gateway incident this shift. INC-001 involved DB connection pool exhausted (2340 users affected) — check if root cause is related.
Output summary:
The incident was acknowledged and added to monitoring. The team will track INC-003 and watch for an escalation pattern.
Incident history:
- INC-001: payment-gateway — DB connection pool exhausted (2340 users affected)
- INC-002: user-auth — JWT key rotation failed (450 users affected)
- INC-003: payment-gateway — Elevated 503 rate post-recovery (210 users affected)
```

**Exit code should be:** `0` (success)

---

## **Step 7: Verify Test Results**

### Checklist: All 3 incidents processed successfully?

- [x] INC-001: CRITICAL → Escalation sub-graph executed (5 steps + PagerDuty)
- [x] INC-002: HIGH → Response plan generated (3 steps)
- [x] INC-003: LOW → Logged + cross-reference note detected

### Checklist: Memory persistence working?

```bash
# Check if memory file was created
ls memory/shift-2024-11-15.json    # macOS/Linux
dir memory\shift-2024-11-15.json   # Windows PowerShell
```

### Checklist: Cross-reference detected?

Look for this text in INC-003 output:
```
Note: This is the second payment-gateway incident this shift. INC-001 involved DB connection pool exhausted (2340 users affected) — check if root cause is related.
```

---

## **Advanced Testing**

### Run with Custom Thread ID:

```bash
# Windows
$env:THREAD_ID="my-custom-thread"; python main.py

# macOS/Linux
THREAD_ID=my-custom-thread python main.py
```

### Run Debug Script:

```bash
python debug_payload.py
```

This shows the internal state and keys for each incident.

### Run Only on Refactored Structure:

```bash
python main.py
```

### Run Only on Original Implementation:

```bash
python run_incidents.py
```

---

## **Troubleshooting**

### Problem: `ModuleNotFoundError: No module named 'langgraph'`

**Solution:**
```bash
pip install -r requirements.txt --upgrade
```

### Problem: `FileNotFoundError: incident_01.json`

**Solution:** Make sure you're running from the project root directory:
```bash
cd /path/to/assignment-07-on-call-incident-handler
python main.py
```

### Problem: `Permission denied: .venv/bin/python`

**Solution (macOS/Linux):**
```bash
chmod +x .venv/bin/python
source .venv/bin/activate
python main.py
```

### Problem: Python version incompatible

**Solution:** Check Python version:
```bash
python --version    # Should be 3.10+
```

If needed, install Python 3.12:
- **Windows:** Download from python.org
- **macOS:** `brew install python@3.12`
- **Linux:** `sudo apt install python3.12` (Ubuntu/Debian)

### Problem: Memory file doesn't clear between runs

**Solution:** The memory file is intentionally deleted at startup:
```bash
# If you need to manually clear:
rm memory/shift-2024-11-15.json     # macOS/Linux
del memory\shift-2024-11-15.json    # Windows PowerShell
```

---

## **Platform-Specific Notes**

### Windows PowerShell
```powershell
# Create venv
python -m venv .venv

# Activate
.\.venv\Scripts\Activate.ps1

# Run
python main.py
```

### macOS (Intel/Apple Silicon)
```bash
# Create venv
python3 -m venv .venv

# Activate
source .venv/bin/activate

# Run
python main.py
```

### Linux (Ubuntu/Debian)
```bash
# Install Python if needed
sudo apt update
sudo apt install python3.12 python3.12-venv

# Create venv
python3.12 -m venv .venv

# Activate
source .venv/bin/activate

# Run
python main.py
```

---

## **CI/CD & Automated Testing**

### GitHub Actions Workflow Example:

Create `.github/workflows/test.yml`:

```yaml
name: Test Assignment 07

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: [3.10, 3.11, 3.12]
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: ${{ matrix.python-version }}
      - run: pip install -r requirements.txt
      - run: python main.py
      - run: python run_incidents.py
```

### Local Testing Script:

```bash
#!/bin/bash
# test.sh - Run all tests

echo "🔍 Testing Assignment 07..."

# Check Python version
PYTHON_VERSION=$(python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "✅ Python version: $PYTHON_VERSION"

# Create venv if needed
if [ ! -d ".venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv .venv
fi

# Activate venv
source .venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt -q

# Run refactored version
echo ""
echo "🚀 Running refactored main.py..."
python main.py

if [ $? -ne 0 ]; then
    echo "❌ main.py failed"
    exit 1
fi

# Run original version
echo ""
echo "🚀 Running original run_incidents.py..."
python run_incidents.py

if [ $? -ne 0 ]; then
    echo "❌ run_incidents.py failed"
    exit 1
fi

echo ""
echo "✅ All tests passed!"
```

**Run:**
```bash
chmod +x test.sh
./test.sh
```

---

## **Docker (Optional)**

If you want to run in a container:

Create `Dockerfile`:

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "main.py"]
```

Build and run:

```bash
docker build -t incident-handler .
docker run incident-handler
```

---

## **Cleanup**

To remove all temporary files:

```bash
# macOS/Linux
rm -rf .venv __pycache__ memory/ nodes/__pycache__ graphs/__pycache__ utils/__pycache__ .pytest_cache

# Windows PowerShell
Remove-Item -Recurse -Force .venv, __pycache__, memory, nodes/__pycache__, graphs/__pycache__, utils/__pycache__, .pytest_cache -ErrorAction SilentlyContinue
```

---

## **Verification Checklist for New System**

- [ ] Python 3.10+ installed
- [ ] Project cloned/copied successfully
- [ ] Virtual environment created
- [ ] Dependencies installed: `pip install -r requirements.txt`
- [ ] All files present: `python -c "from pathlib import Path; print('✅' if all(Path(f).exists() for f in ['incident_01.json', 'main.py', 'graphs/main_graph.py']) else '❌')"`
- [ ] Can import langgraph: `python -c "import langgraph; print('✅ LangGraph installed')"`
- [ ] main.py runs successfully: `python main.py` returns exit code 0
- [ ] All 3 incidents processed
- [ ] Cross-reference detected in INC-003
- [ ] Memory file created: `memory/shift-2024-11-15.json`

---

## **Support**

For issues:
1. Check error message in terminal
2. Verify Python version: `python --version`
3. Verify dependencies: `pip list | grep langgraph`
4. Run test script: `python debug_payload.py`
5. Check README.md for implementation details

---

**Happy testing! 🎉**

