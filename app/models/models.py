# Import SQLAlchemy column types
from sqlalchemy import Column, Integer, String

# Import declarative base creator
from sqlalchemy.orm import declarative_base

# Create base class for models
Base = declarative_base()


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