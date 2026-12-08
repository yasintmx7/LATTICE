import csv
import io
import json
from pathlib import Path
from urllib.parse import quote

import httpx

from .errors import AppError


def validate_file(filename: str, mime: str, data: bytes) -> tuple[str, str | None]:
    suffix = Path(filename).suffix.lower()
    types = {
        ".txt": "text/plain",
        ".csv": "text/csv",
        ".json": "application/json",
        ".pdf": "application/pdf",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }
    expected = types.get(suffix)
    if not expected or mime.split(";")[0] != expected or not data:
        raise AppError("UPLOAD_TYPE", "Unsupported extension or mismatched MIME type", 422)
    if expected.startswith("text/") or suffix == ".json":
        try:
            content = data.decode("utf-8-sig")
            if "\x00" in content or any(ord(c) < 32 and c not in "\r\n\t" for c in content):
                raise ValueError()
            if not content.strip() or len(content) > 500000:
                raise ValueError()
            if suffix == ".json":
                json.loads(content)
            if suffix == ".csv":
                rows = csv.reader(io.StringIO(content), strict=True)
                width = None
                for count, row in enumerate(rows):
                    if count > 50000 or len(row) > 200:
                        raise ValueError()
                    width = width if width is not None else len(row)
                    if len(row) != width:
                        raise ValueError()
            return expected, content
        except (UnicodeError, ValueError, RecursionError, csv.Error) as exc:
            raise AppError(
                "UPLOAD_CONTENT",
                "Text must be bounded UTF-8 with valid JSON or rectangular CSV when selected",
                422,
            ) from exc
    valid = {
        ".pdf": data.startswith(b"%PDF-"),
        ".png": data.startswith(b"\x89PNG\r\n\x1a\n"),
        ".jpg": data.startswith(b"\xff\xd8\xff"),
        ".jpeg": data.startswith(b"\xff\xd8\xff"),
        ".webp": data.startswith(b"RIFF") and data[8:12] == b"WEBP",
    }
    if not valid.get(suffix):
        raise AppError("UPLOAD_SIGNATURE", "File signature does not match its type", 422)
    return expected, None


class PrivateStorage:
    def __init__(self, settings):
        self.settings = settings
        self.root = settings.local_storage.resolve()

    def path(self, key: str):
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root):
            raise AppError("INVALID_OBJECT", "Invalid storage object", 400)
        return path

    async def remote(self, method: str, key: str, data=None, mime=None):
        url = f"{self.settings.supabase_url}/storage/v1/object/{quote(self.settings.storage_bucket, safe='')}/{quote(key, safe='/')}"
        async with httpx.AsyncClient(timeout=20, follow_redirects=False, trust_env=False) as client:
            try:
                result = await client.request(
                    method,
                    url,
                    content=data,
                    headers={
                        "Authorization": f"Bearer {self.settings.supabase_service_key.get_secret_value()}",
                        "Content-Type": mime or "application/octet-stream",
                        "x-upsert": "false",
                    },
                )
            except httpx.HTTPError as exc:
                raise AppError(
                    "STORAGE_UNAVAILABLE", "Private storage is temporarily unavailable", 503, retryable=True
                ) from exc
        if not result.is_success and not (method == "DELETE" and result.status_code == 404):
            raise AppError("STORAGE_UNAVAILABLE", "Private storage operation failed", 503, retryable=True)
        return result.content

    async def put(self, key: str, data: bytes, mime: str):
        if self.settings.storage_mode == "supabase":
            await self.remote("POST", key, data, mime)
        else:
            path = self.path(key)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    async def get(self, key: str):
        if self.settings.storage_mode == "supabase":
            return await self.remote("GET", key)
        try:
            return self.path(key).read_bytes()
        except FileNotFoundError as exc:
            raise AppError("FILE_UNAVAILABLE", "File content is unavailable", 404) from exc

    async def delete(self, key: str):
        if self.settings.storage_mode == "supabase":
            await self.remote("DELETE", key)
        else:
            self.path(key).unlink(missing_ok=True)
