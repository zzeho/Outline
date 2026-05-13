from pydantic import BaseModel

class FolderCreate(BaseModel):
    name: str
    folder_type: str
    parent_id: int | None = None

class FolderUpdate(BaseModel):
    name: str
    folder_type: str
    parent_id: int | None = None

class FolderRead(BaseModel):
    id: int
    name: str
    folder_type: str
    parent_id: int | None = None

    class Config:
        from_attributes = True