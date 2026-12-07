from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

prompt_engine = create_engine(
    settings.PROMPT_DATABASE_URL,
    pool_pre_ping=True,
)

PromptSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=prompt_engine,
)
