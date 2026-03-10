import hashlib
import os
from pathlib import Path
from typing import List, Tuple

from src.core.config import PHOTOS_PATH
from src.core.database import get_session, Photo

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tiff", ".tif"}


def get_file_hash(file_path: str) -> str:
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def scan_photos(photos_path: str = None) -> List[Tuple[str, str, str]]:
    if photos_path is None:
        photos_path = PHOTOS_PATH

    photos_path = Path(photos_path)
    if not photos_path.exists():
        raise FileNotFoundError(f"Photos path does not exist: {photos_path}")

    photos = []
    for root, _, files in os.walk(photos_path):
        for file in files:
            ext = Path(file).suffix.lower()
            if ext in SUPPORTED_EXTENSIONS:
                full_path = os.path.join(root, file)
                file_hash = get_file_hash(full_path)
                photos.append((full_path, file, file_hash))

    return photos


def get_uncaptioned_photos(photos_path: str = None) -> List[Tuple[str, str, str]]:
    scanned = scan_photos(photos_path)

    session = get_session()
    try:
        existing_paths = {p.file_path for p in session.query(Photo.file_path).all()}
        existing_hashes = {p.file_hash for p in session.query(Photo.file_hash).filter(Photo.file_hash != None).all()}

        uncaptioned = []
        for full_path, file_name, file_hash in scanned:
            if full_path not in existing_paths and file_hash not in existing_hashes:
                uncaptioned.append((full_path, file_name, file_hash))

        return uncaptioned
    finally:
        session.close()


def get_all_photos() -> List[Photo]:
    session = get_session()
    try:
        return session.query(Photo).all()
    finally:
        session.close()
