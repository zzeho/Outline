from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app import models
from app.services.auth_service import hash_password, verify_password


router = APIRouter(prefix="", tags=["auth"])

templates = Jinja2Templates(directory="app/templates")


# This function shows the register page.
@router.get("/register")
def register_page(request: Request):
    return templates.TemplateResponse(
        "register.html",
        {
            "request": request
        }
    )


# This function creates a new user account after checking username and password rules.
@router.post("/register")
def register_user(
    request: Request,
    username: str = Form(...),
    password1: str = Form(...),
    password2: str = Form(...),
    db: Session = Depends(get_db)
):
    if password1 != password2:
        return templates.TemplateResponse(
            "register.html",
            {
                "request": request,
                "error": "Passwords do not match."
            }
        )

    existing_user = (
        db.query(models.User)
        .filter(models.User.username == username)
        .first()
    )

    if existing_user:
        return templates.TemplateResponse(
            "register.html",
            {
                "request": request,
                "error": "Username is already taken."
            }
        )

    password_hash = hash_password(password1)

    new_user = models.User(
        username=username,
        password_hash=password_hash
    )

    db.add(new_user)
    db.commit()

    return RedirectResponse(url="/login", status_code=303)


# This function shows the login page.
@router.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse(
        "login.html",
        {
            "request": request
        }
    )


# This function logs the user in if the username and password are correct.
@router.post("/login")
def login_user(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = (
        db.query(models.User)
        .filter(models.User.username == username)
        .first()
    )

    if not user:
        return templates.TemplateResponse(
            "login.html",
            {
                "request": request,
                "error": "Invalid username or password."
            }
        )

    if not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            "login.html",
            {
                "request": request,
                "error": "Invalid username or password."
            }
        )

    request.session["user_id"] = user.id
    request.session["username"] = user.username

    return RedirectResponse(url="/index", status_code=303)


# This function logs the user out by clearing the session.
@router.get("/logout")
def logout_user(request: Request):
    request.session.clear()

    return RedirectResponse(url="/login", status_code=303)