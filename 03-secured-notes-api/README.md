# Secured Notes API

A secured, paginated, CRUD notes service built with **FastAPI**, **Pydantic v2**, and **pytest**.  
Write operations are protected by an API-key dependency injected via FastAPI's `Depends`. All data is stored in memory (no database required).

---

## Quick-start

### 1. Clone / open the project

```bash
cd secured-notes-api
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure your API key

```bash
# Copy the example env file
cp .env.example .env
```

Open `.env` and replace the placeholder:

```dotenv
API_KEY=your-secret-api-key-here
```

Generate a cryptographically strong key with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### 5. Run the server

```bash
uvicorn main:app --reload
```

The API is now available at **http://127.0.0.1:8000**.  
Interactive docs: **http://127.0.0.1:8000/docs**

---

## Authentication

Write endpoints (`POST /notes`, `DELETE /notes/{id}`) require the `X-API-Key` header:

```
X-API-Key: <your key from .env>
```

Missing or incorrect key → **401 Unauthorized**.

---

## Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/notes` | Required | Create a note → **201** |
| `GET` | `/notes?limit={n}&offset={m}` | None | Paginated list → **200** |
| `GET` | `/notes/{id}` | None | Single note → **200 / 404** |
| `DELETE` | `/notes/{id}` | Required | Delete note → **204 / 404** |

### Query parameters for `GET /notes`

| Parameter | Default | Range | Description |
|-----------|---------|-------|-------------|
| `limit` | `10` | 1–100 | Max items to return |
| `offset` | `0` | ≥ 0 | Items to skip |

### List response shape

```json
{
  "items":  [ { "id": 1, "title": "...", "body": "...", "created_at": "..." } ],
  "total":  42,
  "limit":  10,
  "offset": 0
}
```

---

## Sample requests

> Replace `supersecret` with your actual key from `.env`.

### Create a note

```bash
curl -X POST http://127.0.0.1:8000/notes \
  -H "Content-Type: application/json" \
  -H "X-API-Key: supersecret" \
  -d '{"title": "Meeting notes", "body": "Discuss Q3 roadmap."}'
```

**Response (201)**

```json
{
  "id": 1,
  "title": "Meeting notes",
  "body": "Discuss Q3 roadmap.",
  "created_at": "2026-06-29T10:00:00.123456+00:00"
}
```

### List notes (paginated)

```bash
curl "http://127.0.0.1:8000/notes?limit=5&offset=0"
```

### Get a single note

```bash
curl http://127.0.0.1:8000/notes/1
```

### Delete a note

```bash
curl -X DELETE http://127.0.0.1:8000/notes/1 \
  -H "X-API-Key: supersecret"
```

**Response: 204 No Content**

### Attempt without auth (→ 401)

```bash
curl -X POST http://127.0.0.1:8000/notes \
  -H "Content-Type: application/json" \
  -d '{"title": "No key", "body": "Will fail."}'
```

---

## Status codes

| Code | Meaning |
|------|---------|
| 201 | Note created |
| 204 | Note deleted |
| 401 | Missing or invalid API key |
| 404 | Note not found |
| 422 | Validation error (e.g. empty title, missing body) |

---

## Running tests

```bash
pytest -v
```

All 7 tests should pass. The test suite uses `TestClient` and an autouse fixture that resets the in-memory store between tests for full isolation.

```
tests/test_notes.py::test_create_note_authenticated_returns_201     PASSED
tests/test_notes.py::test_create_note_unauthenticated_returns_401   PASSED
tests/test_notes.py::test_list_notes_pagination                     PASSED
tests/test_notes.py::test_get_missing_note_returns_404              PASSED
tests/test_notes.py::test_delete_note_returns_204_then_404          PASSED
tests/test_notes.py::test_create_note_empty_title_returns_422       PASSED
tests/test_notes.py::test_create_note_missing_body_returns_422      PASSED
```

---

## Project structure

```
secured-notes-api/
├── main.py            # FastAPI app + all endpoints
├── models.py          # Pydantic models: NoteCreate, Note, NoteListResponse
├── store.py           # In-memory store with CRUD helpers
├── auth.py            # require_api_key Depends function
├── tests/
│   ├── conftest.py    # TestClient setup, autouse store-reset fixture
│   └── test_notes.py  # 7 TestClient tests
├── .env.example       # Template — copy to .env and fill in API_KEY
├── pytest.ini         # pythonpath = . so tests can import root modules
├── requirements.txt
└── README.md
```

---

## Security notes

- The API key is read from the environment at **request time** so it can be rotated without restarting the server.
- `load_dotenv()` uses `override=False` by default, so environment variables set externally (e.g. in CI) are never silently overridden.
- If `API_KEY` is not set in the environment, **all write requests return 401** (fail-secure).
