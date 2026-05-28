from fastapi import APIRouter, Depends, Request, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app import models

router = APIRouter()


class NoteAutoSave(BaseModel):
    title: str | None = None
    content: str | None = None
    font_family: str | None = None
    font_size: str | None = None
    text_color: str | None = None
    background_color: str | None = None


@router.post("/notes/{note_id}/autosave")
def autosave_note(
    note_id: int,
    data: NoteAutoSave,
    request: Request,
    db: Session = Depends(get_db)
):
    note = (
        db.query(models.Note)
        .filter(
            models.Note.id == note_id,
            models.Note.user_id == request.session["user_id"]
        )
        .first()
    )

    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    if data.title is not None:
        note.title = data.title

    if data.content is not None:
        note.content = data.content

    if data.font_family is not None:
        note.font_family = data.font_family

    if data.font_size is not None:
        note.font_size = data.font_size

    if data.text_color is not None:
        note.text_color = data.text_color

    if data.background_color is not None:
        note.background_color = data.background_color

    db.commit()

    return {"message": "saved"}