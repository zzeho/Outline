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
@router.post("/create")
def create_folder_form(
    request: Request,
    name: str = Form(...),
    parent_id: str = Form(""),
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

# Explanation: This updates a folder name from a normal HTML form.
@router.post("/folders/{folder_id}/rename")
def update_folder(
    folder_id: int,
    request: Request,
    name: str = Form(...),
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

    db.commit()

    if folder_to_update.parent_id is None:
        return RedirectResponse(url="/index", status_code=303)

    return RedirectResponse(
        url=f"/folders/{folder_to_update.parent_id}",
        status_code=303
    )

# Explanation: This deletes a folder from the website using a normal HTML form.
@router.post("/folders/{folder_id}/delete")
def delete_folder_form(
    folder_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    if "user_id" not in request.session:
        return RedirectResponse(url="/login", status_code=303)

    folder_to_delete = (
        db.query(models.Folder)
        .filter(
            models.Folder.id == folder_id,
            models.Folder.user_id == request.session["user_id"]
        )
        .first()
    )

    if not folder_to_delete:
        raise HTTPException(status_code=404, detail="Folder not found")

    db.delete(folder_to_delete)
    db.commit()

    return RedirectResponse(url="/index", status_code=303)

@router.get("/index")
def index(request: Request, db: Session = Depends(get_db)):
    user_id = request.session["user_id"]

    folders = (
        db.query(models.Folder)
        .filter(models.Folder.user_id == user_id)
        .filter(models.Folder.parent_id == None)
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

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "folders": folders,
            "current_folder": None
        }
    )

@router.get("/folders")
def my_folders(request: Request, db: Session = Depends(get_db)):
    folders = db.query(models.Folder).filter(models.Folder.user_id == request.session["user_id"]).all()
    return templates.TemplateResponse(
        "folders.html",
        {
            "request": request,
            "folders": folders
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
        db.query(models.Folder).filter(models.Folder.id == folder_id, models.Folder.user_id == request.session["user_id"]).first()
    )

    child_folders = (
        db.query(models.Folder).filter(models.Folder.parent_id == folder_id).all()
    )

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "folders": child_folders,
            "current_folder": current_folder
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
