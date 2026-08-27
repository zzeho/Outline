from fastapi import APIRouter, Depends, Request, Form, HTTPException, File, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import os
import uuid
from app import models
from app.database import get_db


router = APIRouter()

templates = Jinja2Templates(directory="app/templates")


# Explanation: This gets the five most recently updated notes for the sidebar.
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


# Explanation: This checks that a folder exists and belongs to the logged-in user.
def get_user_folder(folder_id: int, user_id: int, db: Session):
    folder = (
        db.query(models.Folder)
        .filter(
            models.Folder.id == folder_id,
            models.Folder.user_id == user_id
        )
        .first()
    )

    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")

    return folder


# Explanation: This checks that a notebook exists and belongs to the logged-in user.
def get_user_notebook(notebook_id: int, user_id: int, db: Session):
    notebook = (
        db.query(models.Notebook)
        .filter(
            models.Notebook.id == notebook_id,
            models.Notebook.user_id == user_id
        )
        .first()
    )

    if not notebook:
        raise HTTPException(status_code=404, detail="Notebook not found")

    return notebook


# Explanation: This renumbers every page in a notebook so the page numbers stay consecutive.
def normalize_page_numbers(notebook_id: int, user_id: int, db: Session):
    pages = (
        db.query(models.Note)
        .filter(
            models.Note.notebook_id == notebook_id,
            models.Note.user_id == user_id
        )
        .order_by(
            models.Note.page_number.asc(),
            models.Note.id.asc()
        )
        .all()
    )

    for index, page in enumerate(pages, start=1):
        page.page_number = index


# Explanation: This opens the form for creating a new notebook inside a folder.
@router.get("/folders/{folder_id}/new_notebook")
def new_notebook_page(
    folder_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    folder = get_user_folder(folder_id, user_id, db)

    recent_notes = get_recent_notes(request, db)

    return templates.TemplateResponse(
        "new_notebook.html",
        {
            "request": request,
            "folder": folder,
            "recent_notes": recent_notes
        }
    )

# Explanation: This creates a new notebook inside a folder owned by the logged-in user.
@router.post("/folders/{folder_id}/new_notebook")
def create_notebook(
    folder_id: int,
    request: Request,
    title: str = Form(...),
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    get_user_folder(folder_id, user_id, db)

    new_notebook = models.Notebook(
        title=title,
        folder_id=folder_id,
        user_id=user_id
    )

    db.add(new_notebook)
    db.commit()
    db.refresh(new_notebook)

    return RedirectResponse(
        url=f"/notebooks/{new_notebook.id}",
        status_code=303
    )


# Explanation: This opens one notebook and loads its notes in page-number order.
@router.get("/notebooks/{notebook_id}")
def view_notebook(
    notebook_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    notebook = get_user_notebook(notebook_id, user_id, db)

    folder = get_user_folder(notebook.folder_id, user_id, db)

    pages = (
        db.query(models.Note)
        .filter(
            models.Note.notebook_id == notebook_id,
            models.Note.user_id == user_id
        )
        .order_by(
            models.Note.page_number.asc(),
            models.Note.id.asc()
        )
        .all()
    )

    recent_notes = get_recent_notes(request, db)

    return templates.TemplateResponse(
        "notebook.html",
        {
            "request": request,
            "folder": folder,
            "notebook": notebook,
            "pages": pages,
            "recent_notes": recent_notes
        }
    )

# Explanation: This opens a notebook page that represents an uploaded file.
@router.get("/notebooks/{notebook_id}/files/{note_id}")
def view_file_page(
    notebook_id: int,
    note_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    notebook = get_user_notebook(notebook_id, user_id, db)

    file_page = (
        db.query(models.Note)
        .filter(
            models.Note.id == note_id,
            models.Note.notebook_id == notebook_id,
            models.Note.user_id == user_id
        )
        .first()
    )

    if not file_page:
        raise HTTPException(
            status_code=404,
            detail="File page not found"
        )

    if file_page.note_type == "text":
        raise HTTPException(
            status_code=400,
            detail="This is not a file page"
        )

    folder = get_user_folder(
        notebook.folder_id,
        user_id,
        db
    )

    recent_notes = get_recent_notes(request, db)

    file_url = "/" + file_page.file_path.replace("\\", "/")

    return templates.TemplateResponse(
        "file_page.html",
        {
            "request": request,
            "notebook": notebook,
            "folder": folder,
            "file_page": file_page,
            "file_url": file_url,
            "recent_notes": recent_notes
        }
    )

# Explanation: This opens the note editor for creating a new page inside a notebook.
@router.get("/notebooks/{notebook_id}/new_page")
def new_notebook_page_note(
    notebook_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    notebook = get_user_notebook(notebook_id, user_id, db)

    folder = get_user_folder(notebook.folder_id, user_id, db)

    recent_notes = get_recent_notes(request, db)

    return templates.TemplateResponse(
        "note.html",
        {
            "request": request,
            "folder": folder,
            "notebook": notebook,
            "note": None,
            "recent_notes": recent_notes
        }
    )

@router.post("/notebooks/{notebook_id}/add_file")
def add_file_as_page(
    notebook_id: int,
    request: Request,
    attachment: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    notebook = get_user_notebook(notebook_id, user_id, db)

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

    upload_folder = "static/uploads/notebook_files"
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

    highest_page_number = (
        db.query(models.Note)
        .filter(
            models.Note.notebook_id == notebook_id,
            models.Note.user_id == user_id
        )
        .order_by(models.Note.page_number.desc())
        .first()
    )

    if highest_page_number and highest_page_number.page_number:
        next_page_number = highest_page_number.page_number + 1
    else:
        next_page_number = 1

    new_page = models.Note(
        title=original_filename,
        content=None,
        note_type=extension.replace(".", ""),
        file_path=file_path,
        folder_id=notebook.folder_id,
        notebook_id=notebook_id,
        user_id=user_id,
        page_number=next_page_number
    )

    db.add(new_page)
    db.commit()
    db.refresh(new_page)

    return RedirectResponse(
        url=f"/notebooks/{notebook_id}",
        status_code=303
    )

# Explanation: This creates a new note inside a notebook and gives it the next available page number.
@router.post("/notebooks/{notebook_id}/new_page")
def create_notebook_page(
    notebook_id: int,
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

    notebook = get_user_notebook(notebook_id, user_id, db)

    highest_page_number = (
        db.query(models.Note)
        .filter(
            models.Note.notebook_id == notebook_id,
            models.Note.user_id == user_id
        )
        .order_by(models.Note.page_number.desc())
        .first()
    )

    if highest_page_number and highest_page_number.page_number:
        next_page_number = highest_page_number.page_number + 1
    else:
        next_page_number = 1

    new_page = models.Note(
        title=title,
        content=content,
        folder_id=notebook.folder_id,
        user_id=user_id,
        notebook_id=notebook_id,
        page_number=next_page_number,
        font_family=font_family,
        font_size=font_size,
        text_color=text_color,
        background_color=background_color
    )

    db.add(new_page)
    db.commit()
    db.refresh(new_page)

    return RedirectResponse(
        url=f"/notes/{new_page.id}",
        status_code=303
    )


# Explanation: This changes the title of an existing notebook.
@router.post("/notebooks/{notebook_id}/rename")
def rename_notebook(
    notebook_id: int,
    request: Request,
    title: str = Form(...),
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    notebook = get_user_notebook(notebook_id, user_id, db)

    notebook.title = title

    db.commit()

    return RedirectResponse(
        url=f"/notebooks/{notebook_id}",
        status_code=303
    )


# Explanation: This moves one notebook page one position earlier in the page order.
@router.post("/notebooks/{notebook_id}/pages/{note_id}/move_up")
def move_page_up(
    notebook_id: int,
    note_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    get_user_notebook(notebook_id, user_id, db)

    normalize_page_numbers(notebook_id, user_id, db)

    page = (
        db.query(models.Note)
        .filter(
            models.Note.id == note_id,
            models.Note.notebook_id == notebook_id,
            models.Note.user_id == user_id
        )
        .first()
    )

    if not page:
        raise HTTPException(status_code=404, detail="Notebook page not found")

    if page.page_number > 1:
        previous_page = (
            db.query(models.Note)
            .filter(
                models.Note.notebook_id == notebook_id,
                models.Note.user_id == user_id,
                models.Note.page_number == page.page_number - 1
            )
            .first()
        )

        if previous_page:
            previous_page.page_number, page.page_number = (
                page.page_number,
                previous_page.page_number
            )

    db.commit()

    return RedirectResponse(
        url=f"/notebooks/{notebook_id}",
        status_code=303
    )


# Explanation: This moves one notebook page one position later in the page order.
@router.post("/notebooks/{notebook_id}/pages/{note_id}/move_down")
def move_page_down(
    notebook_id: int,
    note_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    get_user_notebook(notebook_id, user_id, db)

    normalize_page_numbers(notebook_id, user_id, db)

    page = (
        db.query(models.Note)
        .filter(
            models.Note.id == note_id,
            models.Note.notebook_id == notebook_id,
            models.Note.user_id == user_id
        )
        .first()
    )

    if not page:
        raise HTTPException(status_code=404, detail="Notebook page not found")

    next_page = (
        db.query(models.Note)
        .filter(
            models.Note.notebook_id == notebook_id,
            models.Note.user_id == user_id,
            models.Note.page_number == page.page_number + 1
        )
        .first()
    )

    if next_page:
        next_page.page_number, page.page_number = (
            page.page_number,
            next_page.page_number
        )

    db.commit()

    return RedirectResponse(
        url=f"/notebooks/{notebook_id}",
        status_code=303
    )

# Explanation: This deletes one notebook page and then fixes the remaining page numbers.
@router.post("/notebooks/{notebook_id}/pages/{note_id}/delete")
def delete_notebook_page(
    notebook_id: int,
    note_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    get_user_notebook(notebook_id, user_id, db)

    page = (
        db.query(models.Note)
        .filter(
            models.Note.id == note_id,
            models.Note.notebook_id == notebook_id,
            models.Note.user_id == user_id
        )
        .first()
    )

    if not page:
        raise HTTPException(status_code=404, detail="Page not found")

    db.delete(page)
    db.flush()

    normalize_page_numbers(notebook_id, user_id, db)

    db.commit()

    return RedirectResponse(
        url=f"/notebooks/{notebook_id}",
        status_code=303
    )

# Explanation: This deletes a notebook, its note blocks, and every note page inside it.
@router.post("/notebooks/{notebook_id}/delete")
def delete_notebook(
    notebook_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    notebook = get_user_notebook(notebook_id, user_id, db)

    folder_id = notebook.folder_id

    pages = (
        db.query(models.Note)
        .filter(
            models.Note.notebook_id == notebook_id,
            models.Note.user_id == user_id
        )
        .all()
    )

    for page in pages:
        note_blocks = (
            db.query(models.NoteBlock)
            .filter(models.NoteBlock.note_id == page.id)
            .all()
        )

        for note_block in note_blocks:
            db.delete(note_block)

        db.delete(page)

    db.flush()

    db.delete(notebook)

    db.commit()

    return RedirectResponse(
        url=f"/folders/{folder_id}",
        status_code=303
    )