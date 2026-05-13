from fastapi import FastAPI

from app.database import Base, engine
from app.routes import folders
from app import models

Base.metadata.create_all(bind=engine)

app = FastAPI()

app.include_router(folders.router)

# Checks that the API is running.
@app.get("/")
def read_root():
    return {"message": "Study workspace API is running"}