import io
import logging
import uuid
from pathlib import Path

from fastapi import UploadFile
from PIL import Image, ImageOps

from app.core.config import get_settings
from app.core.exceptions import AppError

logger = logging.getLogger(__name__)

IMAGE_FORMATS = ["JPEG", "PNG", "WEBP"]
IMAGE_MAX_SIZE = (1200, 1600)


def save_image(file: UploadFile, folder: str) -> str:
    settings = get_settings()
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    data = file.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise AppError(
            413, "FILE_TOO_LARGE", f"이미지는 {settings.MAX_UPLOAD_MB}MB까지 올릴 수 있습니다."
        )

    try:
        with Image.open(io.BytesIO(data), formats=IMAGE_FORMATS) as opened:
            img = ImageOps.exif_transpose(opened)
            img.thumbnail(IMAGE_MAX_SIZE)
    except (OSError, Image.DecompressionBombError):
        raise AppError(
            400, "INVALID_IMAGE", "JPG, PNG, WEBP 이미지만 올릴 수 있습니다."
        ) from None

    directory = Path(settings.UPLOAD_DIR) / folder
    directory.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.webp"
    img.save(directory / name, quality=80)
    return f"/uploads/{folder}/{name}"


def delete_image(url: str) -> None:
    path = Path(get_settings().UPLOAD_DIR) / url.removeprefix("/uploads/")
    try:
        path.unlink(missing_ok=True)
    except OSError:
        logger.exception("이미지 파일 삭제 실패: %s", path.name)
