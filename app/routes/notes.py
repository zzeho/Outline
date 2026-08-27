from fastapi import APIRouter, Depends, Request, Form, HTTPException, File, UploadFile
from pydantic import BaseModel
from typing import Optional
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import os
import uuid
from app import models
from app.database import get_db

router = APIRouter()

templates = Jinja2Templates(directory="app/templates")

# Explanation: This describes the note data that JavaScript sends during auto-save.
class NoteAutoSave(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    font_family: Optional[str] = None
    font_size: Optional[int] = None
    text_color: Optional[str] = None
    background_color: Optional[str] = None

# Explanation: Gets the notes with the newest update time for the logged-in user.
def get_recent_notes(request: Request, db: Session):
    user_id = request.session.get("user_id")

    if not user_id:
        return []

    return (
        db.query(models.Note)
        .filter(models.Note.user_id == user_id)
        .order_by(models.Note.updated_at.desc())
        .limit(5)
        .all()
    )

# Explanation: This uploads a file and connects it to an existing note.
@router.post("/notes/{note_id}/attachments")
def upload_attachment(
    note_id: int,
    request: Request,
    attachment: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        raise HTTPException(status_code=401, detail="Not logged in")

    note = (
        db.query(models.Note)
        .filter(
            models.Note.id == note_id,
            models.Note.user_id == user_id
        )
        .first()
    )

    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    allowed_extensions = {
        ".pdf",
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".txt",
        ".docx",
        ".pptx"
    }

    original_filename = attachment.filename or "file"

    extension = os.path.splitext(original_filename)[1].lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="File type not allowed"
        )

    stored_filename = f"{uuid.uuid4()}{extension}"

    upload_folder = "static/uploads/attachments"
    os.makedirs(upload_folder, exist_ok=True)

    file_path = os.path.join(upload_folder, stored_filename)

    contents = attachment.file.read()

    max_file_size = 20 * 1024 * 1024

    if len(contents) > max_file_size:
        raise HTTPException(
            status_code=400,
            detail="File is too large"
        )

    with open(file_path, "wb") as file:
        file.write(contents)

    new_attachment = models.Attachment(
        filename=original_filename,
        stored_filename=stored_filename,
        file_path=file_path,
        content_type=attachment.content_type,
        file_size=len(contents),
        note_id=note.id,
        user_id=user_id
    )

    db.add(new_attachment)
    db.commit()
    db.refresh(new_attachment)

    return {
        "id": new_attachment.id,
        "filename": new_attachment.filename,
        "url": f"/static/uploads/attachments/{stored_filename}"
    }

# Explanation: This receives a pasted image, saves it in the static uploads folder, and returns its URL.
@router.post("/notes/upload-image")
def upload_note_image(
    request: Request,
    image: UploadFile = File(...),
):
    user_id = request.session.get("user_id")

    if not user_id:
        raise HTTPException(status_code=401, detail="Not logged in")

    allowed_types = {
        "image/png": ".png",
        "image/jpeg": ".jpg",
        "image/webp": ".webp",
        "image/gif": ".gif",
    }

    if image.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Unsupported image type"
        )

    extension = allowed_types[image.content_type]
    filename = f"{uuid.uuid4()}{extension}"

    upload_folder = "static/uploads/note_images"
    os.makedirs(upload_folder, exist_ok=True)

    file_path = os.path.join(upload_folder, filename)

    with open(file_path, "wb") as file:
        file.write(image.file.read())

    return {
        "image_url": f"/static/uploads/note_images/{filename}"
    }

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

    recent_notes = get_recent_notes(request, db)

    return templates.TemplateResponse(
        "note.html",
        {
            "request": request,
            "folder": folder,
            "note": None,
            "recent_notes": recent_notes
        }
    )


# Explanation: This saves a new note to the database with its customization settings.
@router.post("/folders/{folder_id}/new_note")
def create_note(
    folder_id: int,
    request: Request,
    title: str = Form(...),
    content: str = Form(""),
    font_family: str = Form("Arial"),
    font_size: int = Form(16),
    text_color: str = Form("#000000"),
    background_color: str = Form("#ffffff"),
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
        notebook_id=None,
        user_id=user_id,
        font_family=font_family,
        font_size=font_size,
        text_color=text_color,
        background_color=background_color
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

    recent_notes = get_recent_notes(request, db)

    attachments = (db.query(models.Attachment).filter(
        models.Attachment.note_id == note.id,
        models.Attachment.user_id == user_id).all()
    )

    return templates.TemplateResponse(
        "note.html",
        {
            "request": request,
            "folder": folder,
            "note": note,
            "recent_notes": recent_notes,
            "attachments": attachments
        }
    )


# Explanation: This updates an existing note and saves its customization settings.
@router.post("/notes/{note_id}/edit")
def update_note(
    note_id: int,
    request: Request,
    title: str = Form(...),
    content: str = Form(""),
    font_family: str = Form("Arial"),
    font_size: int = Form(16),
    text_color: str = Form("#000000"),
    background_color: str = Form("#ffffff"),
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
    note.font_family = font_family
    note.font_size = font_size
    note.text_color = text_color
    note.background_color = background_color

    db.commit()
    db.refresh(note)

    return RedirectResponse(url=f"/notes/{note.id}", status_code=303)

# Explanation: This saves an existing note automatically when the user types or changes styling.
@router.post("/notes/{note_id}/autosave")
def autosave_note(
    note_id: int,
    data: NoteAutoSave,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        raise HTTPException(status_code=401, detail="Not logged in")

    note = db.query(models.Note).filter(
        models.Note.id == note_id,
        models.Note.user_id == user_id
    ).first()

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
    db.refresh(note)

    return {"message": "saved"}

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