from fastapi import APIRouter, Depends, HTTPException, Request, Form
from sqlalchemy.orm import Session
from typing import List
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from app.database import SessionLocal
from app import models, schemas

router = APIRouter(prefix="", tags=["folders"])
templates = Jinja2Templates(directory="app/templates")

# Explanation: This opens a database session for each request and closes it afterwards.
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Explanation: This creates a new folder, such as a year, period, or course.
@router.post("/", response_model=schemas.FolderRead)
def create_folder(folder: schemas.FolderCreate, db: Session = Depends(get_db)):
    new_folder = models.Folder(
        name=folder.name,
        folder_type=folder.folder_type,
        parent_id=folder.parent_id
    )

    db.add(new_folder)
    db.commit()
    db.refresh(new_folder)

    return new_folder

# Explanation: This returns all folders currently saved in the database.
@router.get("/", response_model=List[schemas.FolderRead])
def get_folders(db: Session = Depends(get_db)):
    return db.query(models.Folder).all()

# Explanation: This updates an existing folder in the database.
@router.put("/{folder_id}", response_model=schemas.FolderRead)
def update_folder(folder_id: int, folder: schemas.FolderUpdate, db: Session = Depends(get_db)):
    folder_to_update = db.query(models.Folder).filter(models.Folder.id == folder_id).first()

    if not folder_to_update:
        raise HTTPException(status_code=404, detail="Folder not found")

    folder_to_update.name = folder.name
    folder_to_update.folder_type = folder.folder_type
    folder_to_update.parent_id = folder.parent_id

    db.commit()
    db.refresh(folder_to_update)

    return folder_to_update

# Explanation: This deletes a folder from the database using its id.
@router.delete("/{folder_id}")
def delete_folder(folder_id: int, db: Session = Depends(get_db)):

    folder_to_delete = db.query(models.Folder).filter(
        models.Folder.id == folder_id
    ).first()

    if not folder_to_delete:
        raise HTTPException(status_code=404, detail="Folder not found")

    db.delete(folder_to_delete)

    db.commit()

    return {
        "message": "Folder deleted successfully"
    }

@router.get("/index")
def index(request: Request, db: Session = Depends(get_db)):
    folders = db.query(models.Folder).all()

    if len(folders) == 0:
        default_folder = None
        child_folders = []

    else:
        default_folder = folders[0]

        child_folders = (
            db.query(models.Folder).filter(models.Folder.parent_id == default_folder.id).all()
        )

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "default_folder": default_folder,
            "child_folders": child_folders,
        }
    )

@router.get("/folders")
def my_folders(request: Request, db: Session = Depends(get_db)):
    folders = db.query(models.Folder).all()
    return templates.TemplateResponse(
        "folders.html",
        {
            "request": request,
            "folders": folders
        }
    )

@router.get("/folders/{folder_id}")
def folder_detail(
    folder_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    current_folder = (
        db.query(models.Folder)
        .filter(models.Folder.id == folder_id)
        .first()
    )

    child_folders = (
        db.query(models.Folder)
        .filter(models.Folder.parent_id == folder_id)
        .all()
    )

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "default_folder": current_folder,
            "child_folders": child_folders,
        }
    )
# This function opens one folder and shows the folders inside it using the same index page layout.
@router.get("/folders/{folder_id}")
def open_folder(
    folder_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    current_folder = (
        db.query(models.Folder)
        .filter(models.Folder.id == folder_id)
        .first()
    )

    child_folders = (
        db.query(models.Folder)
        .filter(models.Folder.parent_id == folder_id)
        .all()
    )

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "default_folder": current_folder,
            "child_folders": child_folders,
        }
    )

# Shows the create-folder form and remembers which folder the new folder should belong to.
@router.get("/new_folder/{parent_id}")
def new_folder(
    request: Request,
    parent_id: int,
):
    return templates.TemplateResponse(
        "new_folder.html",
        {
            "request": request,
            "parent_id": parent_id,
        }
    )

@router.get("/new_folder")
def new_folder_root(request: Request):
    return templates.TemplateResponse(
        "new_folder.html",
        {
            "request": request,
            "parent_id": "",
        }
    )

@router.post("/create")
def create_folder_form(
    name: str = Form(...),
    parent_id: str = Form(""),
    db: Session = Depends(get_db)
):
    if parent_id == "":
        parent_id = None
    else:
        parent_id = int(parent_id)

    new_folder = models.Folder(
        name=name,
        parent_id=parent_id
    )

    db.add(new_folder)
    db.commit()

    return RedirectResponse(url="/folders", status_code=303)