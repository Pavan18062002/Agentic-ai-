import json

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.openapi.utils import get_openapi

from app.auth import verify_api_key
from app.llm import get_classify_response, get_summarise_response
from app.models import ClassifyResponse, SummariseResponse, TextRequest

app = FastAPI(
    title="LLM Summariser & Classifier Service",
    description=(
        "FastAPI service for text summarisation and classification using LLMs. "
        "Both POST endpoints require an `X-API-Key` header."
    ),
    version="1.0.0",
)


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    schema["components"]["securitySchemes"] = {
        "ApiKeyAuth": {
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key",
        }
    }
    for path in schema.get("paths", {}).values():
        for method in path.values():
            method.setdefault("security", [{"ApiKeyAuth": []}])
    app.openapi_schema = schema
    return schema


app.openapi = custom_openapi

_ALLOWED_CATEGORIES = {"bug", "feature", "question", "feedback"}


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


@app.get("/health", tags=["Health"], summary="Liveness check")
async def health() -> dict:
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# /summarise
# ---------------------------------------------------------------------------


@app.post(
    "/summarise",
    response_model=SummariseResponse,
    dependencies=[Depends(verify_api_key)],
    tags=["LLM"],
    summary="Summarise text (≤ 3 sentences)",
)
async def summarise(request: TextRequest) -> SummariseResponse:
    """
    Accepts `{text: str}` and returns `{summary: str, word_count: int}`.

    - Empty text → 422 (Pydantic validation).
    - Missing / wrong `X-API-Key` → 401.
    - LLM returns bad JSON after one retry → 502.
    """
    try:
        data = get_summarise_response(request.text)
        return SummariseResponse(**data)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="LLM returned invalid JSON after one corrective retry.",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"LLM service error: {exc}",
        )


# ---------------------------------------------------------------------------
# /classify
# ---------------------------------------------------------------------------


@app.post(
    "/classify",
    response_model=ClassifyResponse,
    dependencies=[Depends(verify_api_key)],
    tags=["LLM"],
    summary="Classify text into bug / feature / question / feedback",
)
async def classify(request: TextRequest) -> ClassifyResponse:
    """
    Accepts `{text: str}` and returns
    `{category, confidence, rationale}`.

    - `category` is strictly one of: `bug`, `feature`, `question`, `feedback`.
    - Empty text → 422.
    - Missing / wrong `X-API-Key` → 401.
    - LLM bad JSON after retry → 502.
    - LLM returns disallowed category → 502.
    """
    try:
        data = get_classify_response(request.text)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="LLM returned invalid JSON after one corrective retry.",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"LLM service error: {exc}",
        )

    # Guard: reject any category outside the allowed set
    category = data.get("category", "")
    if category not in _ALLOWED_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                f"LLM returned disallowed category '{category}'. "
                f"Allowed values: {sorted(_ALLOWED_CATEGORIES)}."
            ),
        )

    return ClassifyResponse(**data)
