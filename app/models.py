# Import SQLAlchemy column types
from sqlalchemy import Column, Integer, String, ForeignKey

from sqlalchemy.orm import relationship

from app.database import Base


# User database model
class User(Base):

    # SQL table name
    __tablename__ = "users"

    # Primary key ID
    id = Column(Integer, primary_key=True)

    # Unique username field
    username = Column(String, unique=True, nullable=False)

    # Password hash field
    password_hash = Column(String, nullable=False)

class Space(Base):

    # Name of SQL table
    __tablename__ = "spaces"

    # Primary key ID
    id = Column(Integer, primary_key=True)
    
    # User-given name, for example "Year 1", "Period 2", or "Projects"
    name = Column(String, nullable=False)

    # Optional type label, for example "year", "period", "course", or custom
    space_type = Column(String, nullable=True)

    # Owner user ID
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Parent space ID, null means this is a top-level space
    parent_id = Column(Integer, ForeignKey("spaces.id"), nullable=True)

class Folder(Base):
    __tablename__ = "folders"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    folder_type = Column(String, nullable=False)

    parent_id = Column(Integer, ForeignKey("folders.id"), nullable=True)

    children = relationship("Folder")

class Content(Base):
    __tablename__ = "contents"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    content_type = Column(String, nullable=False)
    body = Column(String, nullable=False)
    folder_id = Column(Integer, ForeignKey("folders.id"), nullable=False)