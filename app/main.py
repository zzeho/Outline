from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.database import Base, engine
from app.routes import folders
from app.routes import auth
from app import models
from starlette.middleware.sessions import SessionMiddleware
from app.routes import auth
from app.routes import folders, auth, notes
from app.routes import notebooks
from app.routes import ai

Base.metadata.create_all(bind=engine)

app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key="temporary-secret-key-change-later")
app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(folders.router)
app.include_router(auth.router)
app.include_router(notes.router)
app.include_router(notebooks.router)
app.include_router(ai.router)

@app.get("/")
def read_root():
    return {"message": "Study workspace API is running"}