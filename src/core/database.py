import json
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

from src.core.config import DB_PATH

Base = declarative_base()


class Photo(Base):
    __tablename__ = "photos"

    id = Column(Integer, primary_key=True, autoincrement=True)
    file_path = Column(String(512), unique=True, nullable=False, index=True)
    file_name = Column(String(256), nullable=False)
    file_hash = Column(String(64), index=True)
    caption = Column(Text)
    tags = Column(Text)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def set_tags(self, tags: list):
        self.tags = json.dumps(tags, ensure_ascii=False)

    def get_tags(self) -> list:
        if self.tags:
            return json.loads(self.tags)
        return []


engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
SessionLocal = sessionmaker(bind=engine)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_session():
    return SessionLocal()
