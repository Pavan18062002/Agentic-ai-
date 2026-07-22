import os

# Set required env vars BEFORE any app module is imported so pydantic-settings
# can find them even when no .env file exists (e.g. in CI).
os.environ.setdefault("OPENAI_API_KEY", "test-openai-key")
os.environ.setdefault("API_KEY", "test-api-key")
