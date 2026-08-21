from fastapi import APIRouter, Depends, Request, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import models
from app.database import get_db
from app.services.ai_service import ask_course_ai


router = APIRouter()


class AIQuestion(BaseModel):
    prompt: str
    notebook_id: int


# Explanation: This walks upward through folders until it finds the course folder.
def find_course_folder(folder, user_id: int, db: Session):
    current_folder = folder

    while current_folder:
        if current_folder.is_course:
            return current_folder

        if current_folder.parent_id is None:
            break

        current_folder = (
            db.query(models.Folder)
            .filter(
                models.Folder.id == current_folder.parent_id,
                models.Folder.user_id == user_id
            )
            .first()
        )

    return None


# Explanation: This finds the selected course folder and every folder contained inside it.
def get_course_folder_ids(course_folder_id: int, user_id: int, db: Session):
    folder_ids = [course_folder_id]

    child_folders = (
        db.query(models.Folder)
        .filter(
            models.Folder.parent_id == course_folder_id,
            models.Folder.user_id == user_id
        )
        .all()
    )

    for child_folder in child_folders:
        folder_ids.extend(
            get_course_folder_ids(
                child_folder.id,
                user_id,
                db
            )
        )

    return folder_ids


# Explanation: This receives an AI question, gathers notes from the notebook's course, and returns the AI answer.
@router.post("/ai/ask")
def ask_ai(
    data: AIQuestion,
    request: Request,
    db: Session = Depends(get_db)
):
    user_id = request.session.get("user_id")

    if not user_id:
        raise HTTPException(status_code=401, detail="Not logged in")

    notebook = (
        db.query(models.Notebook)
        .filter(
            models.Notebook.id == data.notebook_id,
            models.Notebook.user_id == user_id
        )
        .first()
    )

    if not notebook:
        raise HTTPException(status_code=404, detail="Notebook not found")

    folder = (
        db.query(models.Folder)
        .filter(
            models.Folder.id == notebook.folder_id,
            models.Folder.user_id == user_id
        )
        .first()
    )

    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")

    course_folder = find_course_folder(folder, user_id, db)

    if not course_folder:
        raise HTTPException(
            status_code=400,
            detail="This notebook is not inside a course folder"
        )

    course_folder_ids = get_course_folder_ids(
        course_folder.id,
        user_id,
        db
    )

    notes = (
        db.query(models.Note)
        .filter(
            models.Note.folder_id.in_(course_folder_ids),
            models.Note.user_id == user_id
        )
        .all()
    )

    course_content = "\n\n".join(
        f"{note.title}\n{note.content or ''}"
        for note in notes
    )

    answer = ask_course_ai(
        data.prompt,
        course_folder.name,
        course_content
    )

    return {
        "answer": answer,
        "course_name": course_folder.name
    }