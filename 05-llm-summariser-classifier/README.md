# LLM Summariser & Classifier Service

A FastAPI service that accepts raw text and returns a structured **summary** or **category tag**, powered by an LLM (OpenAI). Both POST endpoints are secured with an `X-API-Key` header.

---

## Quick Start

### 1 — Install dependencies

```bash
pip install -r requirements.txt
```

### 2 — Configure environment

```bash
cp .env.example .env
# Edit .env and fill in your OPENAI_API_KEY and API_KEY
```

`.env` (never commit this file):
```
OPENAI_API_KEY=sk-...
API_KEY=my-secret-service-key
LLM_MODEL=gpt-4o-mini          # optional
```

### 3 — Run the service

```bash
uvicorn app.main:app --reload
```

Service: <http://localhost:8000>  
Interactive docs (Swagger UI): <http://localhost:8000/docs>

---

## Authentication

Both `POST` endpoints require the header:

```
X-API-Key: <your API_KEY value>
```

Missing or incorrect key → **401 Unauthorized**.

---

## Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET`  | `/health` | None | Liveness check |
| `POST` | `/summarise` | Required | Summarise text (≤ 3 sentences) |
| `POST` | `/classify` | Required | Classify text into `bug / feature / question / feedback` |

---

## Sample Requests

### 1 — POST /summarise — long paragraph → 200

```bash
curl -X POST http://localhost:8000/summarise \
  -H "X-API-Key: my-secret-service-key" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Artificial intelligence is transforming industries across the globe. From healthcare to finance, companies are leveraging machine learning models to automate decisions, improve efficiency, and uncover insights hidden in vast datasets. Natural language processing, in particular, has made it possible for machines to read, summarise, and generate human-like text, opening up entirely new categories of software applications. The pace of adoption is accelerating, with organisations of every size integrating AI into their core workflows to remain competitive in an increasingly data-driven marketplace."
  }'
```

**Response (200):**
```json
{
  "summary": "AI is transforming industries from healthcare to finance through ML-driven automation. NLP now allows machines to process and generate human-like text. Adoption is accelerating across organisations of all sizes.",
  "word_count": 30
}
```

---

### 2 — POST /classify — bug report → 200 with category `bug`

```bash
curl -X POST http://localhost:8000/classify \
  -H "X-API-Key: my-secret-service-key" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "The application crashes every time I click the submit button on the checkout page. This started happening after the latest update and affects all users on iOS 17."
  }'
```

**Response (200):**
```json
{
  "category": "bug",
  "confidence": 0.97,
  "rationale": "The text describes a reproducible crash triggered by a specific user action, which is a classic software defect."
}
```

---

### 3 — POST /classify — no key → 401

```bash
curl -X POST http://localhost:8000/classify \
  -H "Content-Type: application/json" \
  -d '{"text": "How do I reset my password?"}'
```

**Response (401):**
```json
{
  "detail": "Invalid or missing API key."
}
```

---

### 4 — POST /summarise — empty text → 422

```bash
curl -X POST http://localhost:8000/summarise \
  -H "X-API-Key: my-secret-service-key" \
  -H "Content-Type: application/json" \
  -d '{"text": ""}'
```

**Response (422):**
```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": ["body", "text"],
      "msg": "Value error, text must not be empty",
      "input": ""
    }
  ]
}
```

---

## Running Tests

Tests mock the LLM layer — no real OpenAI key required.

```bash
pytest tests/ -v
```

All tests should pass without a `.env` file or network access.

---

## Project Structure

```
llm-summariser-classifier/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI app + endpoints
│   ├── models.py        # Pydantic request / response models
│   ├── auth.py          # X-API-Key Depends dependency
│   ├── config.py        # Settings loaded from environment / .env
│   └── llm.py           # OpenAI client, prompts, retry logic
├── tests/
│   ├── __init__.py
│   ├── conftest.py      # Pre-sets env vars so pytest works without .env
│   └── test_endpoints.py
├── .env.example         # Template — copy to .env and fill in keys
├── requirements.txt
└── README.md
```

---

## Error Behaviour

| Scenario | HTTP Status |
|----------|------------|
| Missing / wrong `X-API-Key` | 401 |
| Empty or whitespace-only `text` | 422 |
| LLM returns invalid JSON (after one corrective retry) | 502 |
| LLM returns a category outside the allowed set | 502 |

---

## Security Notes

- The LLM key (`OPENAI_API_KEY`) and service key (`API_KEY`) are **never** hardcoded; they are loaded exclusively from the environment / `.env`.
- `.env` is in `.gitignore` — only `.env.example` is committed.
