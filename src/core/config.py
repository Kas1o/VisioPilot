import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent.parent.parent.resolve()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_API_BASE = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
OPENAI_API_MODEL = os.getenv("OPENAI_API_MODEL", "gpt-4o")

MAX_CONCURRENT = int(os.getenv("MAX_CONCURRENT", "4"))

DB_PATH = os.path.expandvars(os.getenv("DB_PATH", "./data/photos.db"))
if not os.path.isabs(DB_PATH):
    DB_PATH = str(BASE_DIR / DB_PATH)

PHOTOS_PATH = os.path.expandvars(os.getenv("PHOTOS_PATH", "./data/photos"))
if not os.path.isabs(PHOTOS_PATH):
    PHOTOS_PATH = str(BASE_DIR / PHOTOS_PATH)

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
