from fastapi import APIRouter, Depends, HTTPException, Request, Form, File, UploadFile
from sqlalchemy.orm import Session
from typing import List
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
import os
import shutil
from app.database import SessionLocal
from app import models, schemas

router = APIRouter(prefix="", tags=["folders"])
templates = Jinja2Templates(directory="app/templates")

# Sidebar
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


# Explanation: This opens a database session for each request and closes it afterwards.
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Explanation: This creates a new folder, such as a year, period, or course.
@router.post("/create")
def create_folder_form(
    request: Request,
    name: str = Form(...),
    parent_id: str = Form(""),
    image_url: str = Form(None),
    is_course: bool = Form(False),
    db: Session = Depends(get_db)
):
    if "user_id" not in request.session:
        return RedirectResponse(url="/login", status_code=303)

    user_id = request.session["user_id"]

    if parent_id == "":
        parent_id = None
    else:
        parent_id = int(parent_id)

    new_folder = models.Folder(
        name=name,
        parent_id=parent_id,
        image_url=image_url,
        is_course=is_course,
        user_id=user_id
    )
    db.add(new_folder)
    db.commit()

    if parent_id is None:
        return RedirectResponse(url="/index", status_code=303)

    return RedirectResponse(url=f"/folders/{parent_id}", status_code=303)

# Explanation: This returns all folders currently saved in the database.
@router.get("/", response_model=List[schemas.FolderRead])
def get_folders(request: Request, db: Session = Depends(get_db)):
    if "user_id" not in request.session:
        raise HTTPException(status_code=401, detail="Not logged in")

    user_id = request.session["user_id"]

    return db.query(models.Folder).filter(models.Folder.user_id == user_id).all()

# Explanation: This updates a folder name and saves an uploaded folder image if the user selected one.
@router.post("/folders/{folder_id}/edit")
def edit_folder(
    folder_id: int,
    request: Request,
    name: str = Form(...),
    image_file: UploadFile = File(None),
    db: Session = Depends(get_db)
):
    folder_to_update = (
        db.query(models.Folder)
        .filter(
            models.Folder.id == folder_id,
            models.Folder.user_id == request.session["user_id"]
        )
        .first()
    )

    if not folder_to_update:
        raise HTTPException(status_code=404, detail="Folder not found")

    folder_to_update.name = name

    if image_file and image_file.filename:
        upload_folder = "static/uploads"
        os.makedirs(upload_folder, exist_ok=True)

        file_path = os.path.join(upload_folder, image_file.filename)

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(image_file.file, buffer)

        folder_to_update.image_url = f"/static/uploads/{image_file.filename}"

    db.commit()

    if folder_to_update.parent_id is None:
        return RedirectResponse(url="/index", status_code=303)

    return RedirectResponse(
        url=f"/folders/{folder_to_update.parent_id}",
        status_code=303
    )

# Explanation: This deletes all notes and child folders inside a folder before deleting the folder itself.
def delete_folder_and_contents(folder_id: int, user_id: int, db: Session):
    child_folders = (
        db.query(models.Folder)
        .filter(
            models.Folder.parent_id == folder_id,
            models.Folder.user_id == user_id
        )
        .all()
    )

    for child_folder in child_folders:
        delete_folder_and_contents(child_folder.id, user_id, db)

    db.flush()

    notes_inside_folder = (
        db.query(models.Note)
        .filter(
            models.Note.folder_id == folder_id,
            models.Note.user_id == user_id
        )
        .all()
    )

    for note in notes_inside_folder:
        db.delete(note)

    db.flush()

    folder_to_delete = (
        db.query(models.Folder)
        .filter(
            models.Folder.id == folder_id,
            models.Folder.user_id == user_id
        )
        .first()
    )

    if folder_to_delete:
        db.delete(folder_to_delete)

    db.flush()


# Explanation: This deletes a folder, including all notes and folders inside it.
@router.post("/folders/{folder_id}/delete")
def delete_folder_form(
    folder_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    if "user_id" not in request.session:
        return RedirectResponse(url="/login", status_code=303)

    user_id = request.session["user_id"]

    folder_to_delete = (
        db.query(models.Folder)
        .filter(
            models.Folder.id == folder_id,
            models.Folder.user_id == user_id
        )
        .first()
    )

    if not folder_to_delete:
        raise HTTPException(status_code=404, detail="Folder not found")

    parent_id = folder_to_delete.parent_id

    delete_folder_and_contents(folder_id, user_id, db)

    db.commit()

    if parent_id is None:
        return RedirectResponse(url="/index", status_code=303)

    return RedirectResponse(url=f"/folders/{parent_id}", status_code=303)

@router.get("/index")
def index(request: Request, db: Session = Depends(get_db)):
    user_id = request.session["user_id"]

    folders = (
        db.query(models.Folder)
        .filter(models.Folder.user_id == user_id)
        .filter(models.Folder.parent_id == None)
        .all()
    )

    notebooks = (
        db.query(models.Notebook)
        .filter(models.Notebook.user_id == request.session["user_id"])
        .all()
    )

    if len(folders) == 0:
        create_starter_folders(db, user_id)

        folders = (
            db.query(models.Folder)
            .filter(models.Folder.user_id == user_id)
            .filter(models.Folder.parent_id == None)
            .all()
        )

    recent_notes = get_recent_notes(request, db)

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "folders": folders,
            "current_folder": None,
            "notes": [],
            "recent_notes": recent_notes,
            "notebooks": notebooks
        }
    )

@router.get("/folders")
def my_folders(request: Request, db: Session = Depends(get_db)):
    folders = db.query(models.Folder).filter(models.Folder.user_id == request.session["user_id"]).all()

    recent_notes = get_recent_notes(request, db)

    return templates.TemplateResponse(
        "folders.html",
        {
            "request": request,
            "folders": folders,
            "recent_notes": recent_notes
        }
    )

# Explanation: This opens a folder and shows the folders and notes inside it.
@router.get("/folders/{folder_id}")
def open_folder(
    folder_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse(url="/login", status_code=303)

    current_folder = db.query(models.Folder).filter(
        models.Folder.id == folder_id,
        models.Folder.user_id == user_id
    ).first()

    if not current_folder:
        raise HTTPException(status_code=404, detail="Folder not found")

    folders = db.query(models.Folder).filter(
        models.Folder.parent_id == folder_id,
        models.Folder.user_id == user_id
    ).all()

    notes = db.query(models.Note).filter(
        models.Note.folder_id == folder_id,
        models.Note.notebook_id == None,
        models.Note.user_id == user_id
    ).all()

    notebooks = db.query(models.Notebook).filter(
        models.Notebook.folder_id == folder_id,
        models.Notebook.user_id == user_id
    ).all()

    recent_notes = get_recent_notes(request, db)

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "current_folder": current_folder,
            "folders": folders,
            "notes": notes,
            "notebooks": notebooks,
            "recent_notes": recent_notes
        }
    )

# Explanation: This creates the three starter folders for a new user.
def create_starter_folders(db: Session, user_id: int):
    starter_names = ["Year 1", "Year 2", "Year 3"]

    for name in starter_names:
        folder = models.Folder(
            name=name,
            parent_id=None,
            user_id=user_id
        )

        db.add(folder)

    db.commit()

# Explanation: Shows the create-folder form for creating a folder inside another folder.
@router.get("/new_folder/{parent_id}")
def new_folder(
    request: Request,
    parent_id: int,
    db: Session = Depends(get_db)
):
    recent_notes = get_recent_notes(request, db)

    return templates.TemplateResponse(
        "new_folder.html",
        {
            "request": request,
            "parent_id": parent_id,
            "recent_notes": recent_notes
        }
    )

# Explanation: Shows the create-folder form for creating a root-level folder.
@router.get("/new_folder")
def new_folder_root(
    request: Request,
    db: Session = Depends(get_db)
):
    recent_notes = get_recent_notes(request, db)

    return templates.TemplateResponse(
        "new_folder.html",
        {
            "request": request,
            "parent_id": "",
            "recent_notes": recent_notes
        }
    )