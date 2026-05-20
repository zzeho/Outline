from fastapi import APIRouter, Depends, Request, Form, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app import models
from app.database import get_db


router = APIRouter()

templates = Jinja2Templates(directory="app/templates")


# Explanation: This opens the note.html page for creating a new note inside a specific folder.
@router.get("/folders/{folder_id}/new_note")
def new_note_page(
    folder_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    folder = db.query(models.Folder).filter(
        models.Folder.id == folder_id,
        models.Folder.user_id == user_id
    ).first()

    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")

    return templates.TemplateResponse(
        "note.html",
        {
            "request": request,
            "folder": folder,
            "note": None
        }
    )


# Explanation: This saves a new note to the database.
@router.post("/folders/{folder_id}/new_note")
def create_note(
    folder_id: int,
    request: Request,
    title: str = Form(...),
    content: str = Form(""),
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    folder = db.query(models.Folder).filter(
        models.Folder.id == folder_id,
        models.Folder.user_id == user_id
    ).first()

    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")

    new_note = models.Note(
        title=title,
        content=content,
        folder_id=folder_id,
        user_id=user_id
    )

    db.add(new_note)
    db.commit()
    db.refresh(new_note)

    return RedirectResponse(url=f"/notes/{new_note.id}", status_code=303)


# Explanation: This opens an existing note in note.html.
@router.get("/notes/{note_id}")
def view_note(
    note_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    note = db.query(models.Note).filter(
        models.Note.id == note_id,
        models.Note.user_id == user_id
    ).first()

    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    folder = db.query(models.Folder).filter(
        models.Folder.id == note.folder_id,
        models.Folder.user_id == user_id
    ).first()

    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")

    return templates.TemplateResponse(
        "note.html",
        {
            "request": request,
            "folder": folder,
            "note": note
        }
    )


# Explanation: This updates an existing note after pressing save.
@router.post("/notes/{note_id}/edit")
def update_note(
    note_id: int,
    request: Request,
    title: str = Form(...),
    content: str = Form(""),
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    note = db.query(models.Note).filter(
        models.Note.id == note_id,
        models.Note.user_id == user_id
    ).first()

    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    note.title = title
    note.content = content

    db.commit()
    db.refresh(note)

    return RedirectResponse(url=f"/notes/{note.id}", status_code=303)

# Explanation: This deletes a note and redirects back to the folder that contained it.
@router.post("/notes/{note_id}/delete")
def delete_note(
    note_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    note = db.query(models.Note).filter(
        models.Note.id == note_id,
        models.Note.user_id == user_id
    ).first()

    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    folder_id = note.folder_id

    db.delete(note)
    db.commit()

    return RedirectResponse(url=f"/folders/{folder_id}", status_code=303)