"""Safe image upload validation and UUID-renamed storage (US-11, US-16, US-24)."""

from __future__ import annotations

import uuid
from pathlib import Path
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename


def _has_valid_image_signature(header: bytes, ext: str) -> bool:
    """Verify basic magic bytes so non-image payloads cannot masquerade as images."""
    if ext == "png":
        return header.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in {"jpg", "jpeg"}:
        return header.startswith(b"\xff\xd8\xff")
    if ext == "webp":
        return header[:4] == b"RIFF" and header[8:12] == b"WEBP"
    return False


class UploadService:
    """Validates extension, byte signature, size limit, and renames uploaded images."""

    def __init__(
        self,
        upload_dir: str | Path,
        allowed_extensions: set[str],
        max_bytes: int,
    ) -> None:
        self.upload_dir = Path(upload_dir)
        self.allowed_extensions = {e.lower().lstrip(".") for e in allowed_extensions}
        self.max_bytes = max_bytes

    def save_image(
        self,
        file_storage: FileStorage | None,
        subfolder: str,
        prefix: str,
        static_base_url: str = "/static/uploads/products",
    ) -> str:
        """Validate and save an uploaded image under subfolder; return static URL."""
        if not file_storage or not file_storage.filename:
            raise ValueError("Please select an image file to upload.")

        original_name = secure_filename(file_storage.filename)
        if "." not in original_name:
            raise ValueError("Uploaded file must have a valid image extension.")

        ext = original_name.rsplit(".", 1)[1].lower()
        if ext not in self.allowed_extensions:
            allowed_list = ", ".join(sorted(self.allowed_extensions))
            raise ValueError(f"Unsupported file type '.{ext}'. Allowed types: {allowed_list}.")

        stream = file_storage.stream
        stream.seek(0, 2)
        size = stream.tell()
        stream.seek(0)

        if size <= 0:
            raise ValueError("Uploaded image file is empty.")
        if size > self.max_bytes:
            max_mb = self.max_bytes / (1024 * 1024)
            raise ValueError(f"Image exceeds the maximum allowed size of {max_mb:.1f} MB.")

        header = stream.read(16)
        stream.seek(0)
        if not _has_valid_image_signature(header, ext):
            raise ValueError("File contents do not match a valid PNG, JPG, or WEBP image.")

        safe_sub = secure_filename(str(subfolder)) or "general"
        target_dir = self.upload_dir / safe_sub
        target_dir.mkdir(parents=True, exist_ok=True)
        renamed = f"{prefix}_{uuid.uuid4().hex}.{ext}"
        dest_path = target_dir / renamed
        file_storage.save(dest_path)

        return f"{static_base_url.rstrip('/')}/{safe_sub}/{renamed}"

    def save_product_image(self, file_storage: FileStorage | None, product_id: int) -> str:
        """Validate and save a product image; return its relative static URL path."""
        return self.save_image(
            file_storage=file_storage,
            subfolder=str(product_id),
            prefix=f"prod_{product_id}",
            static_base_url="/static/uploads/products",
        )
