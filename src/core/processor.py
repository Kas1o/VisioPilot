import logging
import concurrent.futures
from pathlib import Path

from src.core.config import MAX_CONCURRENT, PHOTOS_PATH
from src.core.database import get_session, Photo, init_db
from src.core.scanner import get_uncaptioned_photos, get_file_hash
from src.core.captions import CaptionClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class PhotoProcessor:
    def __init__(self, photos_path: str = None, max_concurrent: int = None):
        self.photos_path = photos_path or PHOTOS_PATH
        self.max_concurrent = max_concurrent or MAX_CONCURRENT
        self.caption_client = CaptionClient()
        init_db()

    def process_photo(self, full_path: str, file_name: str, file_hash: str) -> Photo:
        try:
            logger.info(f"Processing: {file_name}")
            result = self.caption_client.caption_image(full_path)

            session = get_session()
            try:
                photo = Photo(
                    file_path=full_path,
                    file_name=file_name,
                    file_hash=file_hash,
                    description=result.get("description", ""),
                )
                photo.set_tags(result.get("tags", []))
                session.add(photo)
                session.commit()
                logger.info(f"Completed: {file_name} -> {result.get('description', '')[:50]}...")
                return photo
            finally:
                session.close()

        except Exception as e:
            logger.error(f"Error processing {file_name}: {e}")
            raise

    def process_all(self) -> int:
        uncaptioned = get_uncaptioned_photos(self.photos_path)
        total = len(uncaptioned)

        if total == 0:
            logger.info("No new photos to process")
            return 0

        logger.info(f"Found {total} photos to caption")

        processed = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_concurrent) as executor:
            futures = {
                executor.submit(self.process_photo, full_path, file_name, file_hash): (full_path, file_name)
                for full_path, file_name, file_hash in uncaptioned
            }

            for future in concurrent.futures.as_completed(futures):
                try:
                    future.result()
                    processed += 1
                except Exception as e:
                    full_path, file_name = futures[future]
                    logger.error(f"Failed to process {file_name}: {e}")

        logger.info(f"Processed {processed}/{total} photos")
        return processed


def run_processor():
    processor = PhotoProcessor()
    processor.process_all()


if __name__ == "__main__":
    run_processor()
