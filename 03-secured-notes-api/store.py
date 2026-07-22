from __future__ import annotations

from datetime import datetime, timezone

from models import Note

# In-memory store: {note_id: Note}
_store: dict[int, Note] = {}
_counter: int = 0


def create_note(title: str, body: str) -> Note:
    """Insert a new note and return it with server-assigned id and timestamp."""
    global _counter
    _counter += 1
    note = Note(
        id=_counter,
        title=title,
        body=body,
        created_at=datetime.now(timezone.utc),
    )
    _store[note.id] = note
    return note


def list_notes(limit: int, offset: int) -> tuple[list[Note], int]:
    """Return a page of notes and the total count."""
    all_notes = list(_store.values())
    return all_notes[offset : offset + limit], len(all_notes)


def get_note_by_id(note_id: int) -> Note | None:
    """Return a single note by id, or None if not found."""
    return _store.get(note_id)


def delete_note_by_id(note_id: int) -> bool:
    """Delete a note by id. Returns True on success, False if not found."""
    if note_id not in _store:
        return False
    del _store[note_id]
    return True


def reset() -> None:
    """Clear the store and reset the counter — used in tests only."""
    global _counter
    _store.clear()
    _counter = 0
