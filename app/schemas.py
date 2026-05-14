from pydantic import BaseModel
from typing import Optional


class FolderCreate(BaseModel):
    name: str
    folder_type: str
    parent_id: Optional[int] = None

class FolderUpdate(BaseModel):
    name: str
    folder_type: str
    parent_id: Optional[int] = None

class FolderRead(BaseModel):
    id: int
    name: str
    folder_type: str
    parent_id: Optional[int] = None

    class Config:
        from_attributes = True