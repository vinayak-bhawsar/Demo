from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from core.settings import settings
from app.logger import logger


# -------------------------------------------------------------------
# Database Engine
# -------------------------------------------------------------------
# Creates the SQLAlchemy engine using the database URL configured
# through the application settings.
#
# pool_pre_ping=True checks pooled connections before using them.
# This helps prevent errors caused by stale database connections.
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
)


# -------------------------------------------------------------------
# Database Session Factory
# -------------------------------------------------------------------
# SessionLocal is a factory used to create a new database session
# whenever the application needs to interact with the database.
#
# autoflush=False:
# Gives the application explicit control over when pending changes
# are flushed to the database.
#
# expire_on_commit=False:
# Keeps already-loaded ORM object attributes accessible after
# db.commit() without automatically refreshing them from the database.
SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autoflush=False,
    expire_on_commit=False,
)


# -------------------------------------------------------------------
# SQLAlchemy Declarative Base
# -------------------------------------------------------------------
# All SQLAlchemy ORM models inherit from this Base class.
#
# SQLAlchemy uses this base to keep track of the application's
# database models and their table mappings.
class Base(DeclarativeBase):
    pass


# -------------------------------------------------------------------
# Database Connection Check
# -------------------------------------------------------------------
# Verifies that the application can successfully communicate with
# the database.
#
# SELECT 1 is a lightweight query used only to test connectivity.
def check_database_connection() -> None:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        logger.info("Database connected successfully.")

    except Exception:
        logger.exception("Failed to connect to the database.")
        raise


# -------------------------------------------------------------------
# FastAPI Database Dependency
# -------------------------------------------------------------------
# Creates a database session for the duration of an API request
# and guarantees that the session is closed afterward.
#
# FastAPI will inject this session into routes using:
#
#     db: Session = Depends(get_db)
#
# The finally block ensures that the database session is closed
# even if an exception occurs during the request.
def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()

    try:
        yield db

    except Exception:
        logger.exception("Database session error.")
        raise

    finally:
        db.close()