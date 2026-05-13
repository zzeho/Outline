# Import SQLAlchemy engine creator
from sqlalchemy import create_engine

# Import Base metadata from models
from app.models.models import Base

# PostgreSQL connection URL
DATABASE_URL = "postgresql://outline_user:yourpassword@localhost/outline_db"

# Create database engine
engine = create_engine(DATABASE_URL)

# Create all tables from model classes
Base.metadata.create_all(engine)

print("Tables created!")