from __future__ import annotations

from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, status

from auth import require_api_key
from models import Note, NoteCreate, NoteListResponse
from store import create_note, delete_note_by_id, get_note_by_id, list_notes

# Load .env file (if present). Does NOT override variables already set in the
# process environment, so test fixtures that pre-set API_KEY are unaffected.
load_dotenv()

app = FastAPI(
    title="Secured Notes API",
    description=(
        "A secured, paginated CRUD notes service. "
        "Write endpoints require an X-API-Key header."
    ),
    version="1.0.0",
)

# ---------------------------------------------------------------------------
# Write endpoints — both guarded by the single require_api_key dependency
# ---------------------------------------------------------------------------


@app.post(
    "/notes",
    response_model=Note,
    status_code=status.HTTP_201_CREATED,
    summary="Create a note (auth required)",
)
async def create_note_endpoint(
    note_in: NoteCreate,
    _: Annotated[None, Depends(require_api_key)],
) -> Note:
    """Create a new note. Requires a valid X-API-Key header. Returns 201."""
    return create_note(note_in.title, note_in.body)


@app.delete(
    "/notes/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a note (auth required)",
)
async def delete_note_endpoint(
    note_id: int,
    _: Annotated[None, Depends(require_api_key)],
) -> None:
    """Delete a note by id. Requires a valid X-API-Key header. Returns 204."""
    if not delete_note_by_id(note_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Note {note_id} not found.",
        )


# ---------------------------------------------------------------------------
# Read endpoints — no authentication required
# ---------------------------------------------------------------------------


@app.get(
    "/notes",
    response_model=NoteListResponse,
    summary="List notes (paginated)",
)
async def list_notes_endpoint(
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
        description="Maximum number of notes to return (1–100).",
    ),
    offset: int = Query(
        default=0,
        ge=0,
        description="Number of notes to skip before returning results.",
    ),
) -> NoteListResponse:
    """Return a paginated list of notes plus total count, limit, and offset."""
    items, total = list_notes(limit=limit, offset=offset)
    return NoteListResponse(items=items, total=total, limit=limit, offset=offset)


@app.get(
    "/notes/{note_id}",
    response_model=Note,
    summary="Get a single note",
)
async def get_note_endpoint(note_id: int) -> Note:
    """Retrieve one note by its id. Returns 404 if not found."""
    note = get_note_by_id(note_id)
    if note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Note {note_id} not found.",
        )
    return note
