# Weather & Jokes API

An internal FastAPI gateway that wraps **OpenWeatherMap** and **JokeAPI** behind clean, typed, documented endpoints — so consumers never touch raw upstream JSON or leaked API keys.

---

## Tech Stack

- **Python 3.11+**
- **FastAPI** — typed endpoints, auto-generated `/docs`
- **httpx** — async-friendly HTTP client for upstream calls
- **Pydantic v2** — request/response validation models
- **python-dotenv** — loads secrets from `.env`

---

## Project Structure

```
weather-jokes-api/
├── main.py           # FastAPI application
├── requirements.txt  # Python dependencies
├── .env.example      # Template for environment variables (committed)
├── .env              # Your real secrets          (NOT committed — in .gitignore)
├── .gitignore
└── README.md
```

---

## Quick Start

### 1. Clone / enter the project directory

```bash
cd weather-jokes-api
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv

# Windows PowerShell
.\venv\Scripts\Activate.ps1

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up your environment variables

Copy `.env.example` to `.env` and add your [OpenWeatherMap API key](https://openweathermap.org/api):

```bash
cp .env.example .env
# Then edit .env and set OPENWEATHER_API_KEY=<your_key>
```

`.env` contents:
```
OPENWEATHER_API_KEY=your_openweathermap_api_key_here
```

### 5. Run the server

```bash
fastapi dev main.py
```

The server starts at **http://127.0.0.1:8000**.  
Interactive API docs: **http://127.0.0.1:8000/docs**

---

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Liveness check — `{"status": "ok"}` |
| GET | `/weather?city={city}` | Current weather for a city (trimmed + typed) |
| GET | `/joke` | A random joke (normalised into setup/delivery) |

---

## Sample Requests & Responses

### 1. Successful weather lookup

```
GET /weather?city=London
```

**Response 200 OK**
```json
{
  "city": "London",
  "temp_c": 14.53,
  "conditions": "overcast clouds"
}
```

---

### 2. Unknown city → 404

```
GET /weather?city=NotARealCity
```

**Response 404 Not Found**
```json
{
  "detail": "City 'NotARealCity' not found. Please check the city name and try again."
}
```

---

### 3. Missing `city` parameter → 422

```
GET /weather
```

**Response 422 Unprocessable Entity** *(FastAPI validation)*
```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["query", "city"],
      "msg": "Field required",
      "input": null
    }
  ]
}
```

---

### 4. Successful joke fetch

```
GET /joke
```

**Response 200 OK** *(two-part joke)*
```json
{
  "setup": "Why don't scientists trust atoms?",
  "delivery": "Because they make up everything!"
}
```

**Response 200 OK** *(single-line joke normalised)*
```json
{
  "setup": "I told my wife she was drawing her eyebrows too high. She looked surprised.",
  "delivery": ""
}
```

---

## Error Reference

| Status | Cause |
|--------|-------|
| 200 | Success |
| 404 | City not recognised by OpenWeatherMap |
| 422 | `city` query parameter missing (FastAPI auto-validation) |
| 500 | `OPENWEATHER_API_KEY` not set on the server |
| 502 | Upstream API (OpenWeatherMap / JokeAPI) unreachable |

---

## Interactive Docs

All three endpoints — including their Pydantic request/response schemas — are visible at:

```
http://127.0.0.1:8000/docs
```

---

## Security Notes

- The `OPENWEATHER_API_KEY` is loaded from the environment via `python-dotenv`.  
- `.env` is listed in `.gitignore` and is **never committed**.  
- `.env.example` (no real key) is committed as a setup template.
