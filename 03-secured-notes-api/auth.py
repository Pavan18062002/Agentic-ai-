from __future__ import annotations

import os

from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

api_key_header = APIKeyHeader(name="x-api-key", auto_error=False)


async def require_api_key(
    x_api_key: str | None = Security(api_key_header),
) -> None:
    """
    FastAPI dependency that enforces X-API-Key header authentication.

    The expected key is read from the API_KEY environment variable at
    request time so it can be rotated without restarting the server.

    Raises HTTP 401 when:
    - The header is missing entirely
    - The header value does not match the configured API_KEY
    - The API_KEY environment variable is not set (misconfigured server)
    """
    expected: str | None = os.getenv("API_KEY")
    if not expected or not x_api_key or x_api_key != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
            headers={"WWW-Authenticate": "ApiKey"},
        )
