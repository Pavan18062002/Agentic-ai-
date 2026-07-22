from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
OPENAI_TIMEOUT = int(os.getenv("OPENAI_TIMEOUT", "30"))

RESEARCH_AGENT_HOST = "localhost"
RESEARCH_AGENT_PORT = 8001
RESEARCH_AGENT_URL = f"http://{RESEARCH_AGENT_HOST}:{RESEARCH_AGENT_PORT}"

WRITER_AGENT_HOST = "localhost"
WRITER_AGENT_PORT = 8002
WRITER_AGENT_URL = f"http://{WRITER_AGENT_HOST}:{WRITER_AGENT_PORT}"
