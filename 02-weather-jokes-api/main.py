"""
Weather & Jokes API Gateway
----------------------------
Exposes three typed FastAPI endpoints that wrap OpenWeatherMap and JokeAPI
behind clean Pydantic-validated responses.
"""

import os

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

load_dotenv()  # reads .env (if present) into os.environ

OPENWEATHER_BASE = "https://api.openweathermap.org/data/2.5/weather"
JOKEAPI_BASE = (
    "https://v2.jokeapi.dev/joke/Programming,Miscellaneous,Pun,Christmas"
    "?safe-mode&blacklistFlags=nsfw,religious,political,racist,sexist,explicit"
)

# ---------------------------------------------------------------------------
# Pydantic response models
# ---------------------------------------------------------------------------


class HealthResponse(BaseModel):
    status: str


class WeatherResponse(BaseModel):
    city: str
    temp_c: float
    conditions: str


class JokeResponse(BaseModel):
    setup: str
    delivery: str


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Weather & Jokes API",
    description=(
        "An internal gateway that wraps OpenWeatherMap and JokeAPI behind "
        "clean, typed, documented endpoints."
    ),
    version="1.0.0",
)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.get("/health", response_model=HealthResponse, tags=["Health"])
def health() -> HealthResponse:
    """Liveness check — always returns {\"status\": \"ok\"}."""
    return HealthResponse(status="ok")


@app.get("/weather", response_model=WeatherResponse, tags=["Weather"])
def get_weather(
    city: str = Query(..., description="Name of the city to fetch weather for"),
) -> WeatherResponse:
    """
    Fetch current weather for *city* from OpenWeatherMap and return a trimmed,
    typed response.

    * **200** — city found; returns `city`, `temp_c`, `conditions`
    * **404** — city not recognised by OpenWeatherMap
    * **422** — `city` query parameter missing (FastAPI validation)
    * **502** — upstream OpenWeatherMap unreachable
    """
    api_key = os.environ.get("OPENWEATHER_API_KEY", "")
    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="Server misconfiguration: OPENWEATHER_API_KEY is not set.",
        )

    params = {"q": city, "appid": api_key, "units": "metric"}

    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.get(OPENWEATHER_BASE, params=params)
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not reach OpenWeatherMap: {exc}",
        ) from exc

    if response.status_code == 404:
        raise HTTPException(
            status_code=404,
            detail=f"City '{city}' not found. Please check the city name and try again.",
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=f"Upstream OpenWeatherMap error (status {response.status_code}).",
        )

    data = response.json()

    return WeatherResponse(
        city=data["name"],
        temp_c=round(data["main"]["temp"], 2),
        conditions=data["weather"][0]["description"],
    )


@app.get("/joke", response_model=JokeResponse, tags=["Jokes"])
def get_joke() -> JokeResponse:
    """
    Fetch a random joke from JokeAPI.

    Two-part jokes return a `setup` + `delivery`.
    Single-line jokes are normalised: the joke text goes into `setup` and
    `delivery` is an empty string.

    * **200** — joke returned
    * **502** — upstream JokeAPI unreachable
    """
    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.get(JOKEAPI_BASE)
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not reach JokeAPI: {exc}",
        ) from exc

    if response.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=f"Upstream JokeAPI error (status {response.status_code}).",
        )

    data = response.json()

    if data.get("type") == "twopart":
        return JokeResponse(setup=data["setup"], delivery=data["delivery"])

    # Normalise single-line jokes into the same two-field shape
    return JokeResponse(setup=data.get("joke", "No joke available."), delivery="")
