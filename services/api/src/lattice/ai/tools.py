"""Read-only authorized tools. Generated tool proposals never execute themselves."""

from datetime import UTC, datetime

from pydantic import Field
from sqlalchemy import select, text

from ..errors import AppError
from ..models import Evidence, Upload
from ..schemas import StrictModel


class DatabaseSearchInput(StrictModel):
    query: str = Field(min_length=1, max_length=500)
    limit: int = Field(default=5, ge=1, le=5)


class DatabaseSearchOutput(StrictModel):
    evidence: list[dict]


class ToolRegistry:
    def catalog(self):
        available = {
            "name": "database_search",
            "description": "Search owned eligible evidence; read only",
            "input_schema": DatabaseSearchInput.model_json_schema(),
            "output_schema": DatabaseSearchOutput.model_json_schema(),
            "permissions": ["workspace:read"],
            "timeout_seconds": 5,
            "execution_limit": 1,
            "side_effects": [],
            "available": True,
        }
        return [
            available,
            *[
                {
                    "name": name,
                    "description": "Unavailable until a later connector phase",
                    "input_schema": {"type": "object", "additionalProperties": False},
                    "output_schema": {"type": "object"},
                    "permissions": ["not_granted"],
                    "timeout_seconds": 5,
                    "execution_limit": 0,
                    "side_effects": [],
                    "available": False,
                }
                for name in (
                    "web_search",
                    "social_search",
                    "website_extraction",
                    "news_search",
                    "academic_search",
                    "image_analysis",
                    "document_extraction",
                    "blockchain_research",
                )
            ],
        ]

    def validate(self, name, arguments, permissions):
        if name != "database_search" or "workspace:read" not in permissions:
            raise AppError("TOOL_DENIED", "Tool is unavailable or permission is missing", 403)
        return DatabaseSearchInput.model_validate(arguments)

    async def execute(self, db, workspace, name, arguments, permissions):
        data = self.validate(name, arguments, permissions)
        rows = list(
            await db.scalars(
                select(Evidence)
                .where(
                    Evidence.workspace_id == workspace,
                    text("to_tsvector('simple',content) @@ plainto_tsquery('simple',:q)").bindparams(
                        q=data.query
                    ),
                )
                .order_by(Evidence.created_at.desc())
                .limit(data.limit)
            )
        )
        result = []
        for row in rows:
            file_id = row.provenance.get("file_id")
            if file_id:
                upload = await db.get(Upload, file_id)
                if (
                    not upload
                    or upload.workspace_id != workspace
                    or upload.deleted_at
                    or upload.expires_at <= datetime.now(UTC)
                ):
                    continue
            result.append(
                {
                    "id": row.id,
                    "excerpt": row.content[:1000],
                    "content_hash": row.content_hash,
                    "verification_status": row.verification_status,
                }
            )
        return DatabaseSearchOutput(evidence=result).model_dump()


def image_dimensions(data: bytes, mime: str):
    """Bounded header inspection for future vision handoff, not an image decoder."""
    import struct

    if len(data) > 4 * 1024 * 1024:
        raise AppError("IMAGE_SIZE", "Vision input is limited to 4 MiB", 422)
    if (
        mime == "image/png"
        and data.startswith(b"\x89PNG\r\n\x1a\n")
        and len(data) >= 24
        and data[12:16] == b"IHDR"
    ):
        width, height = struct.unpack(">II", data[16:24])
    elif mime == "image/jpeg" and data.startswith(b"\xff\xd8"):
        pos = 2
        width = height = 0
        for _ in range(1000):
            if pos + 4 > len(data) or data[pos] != 255:
                break
            marker = data[pos + 1]
            pos += 2
            if marker in {0xD8, 0xD9}:
                continue
            length = int.from_bytes(data[pos : pos + 2], "big")
            if length < 2 or pos + length > len(data):
                break
            if marker in {0xC0, 0xC1, 0xC2} and length >= 7:
                height = int.from_bytes(data[pos + 3 : pos + 5], "big")
                width = int.from_bytes(data[pos + 5 : pos + 7], "big")
                break
            pos += length
    else:
        raise AppError("VISION_TYPE_UNAVAILABLE", "Vision handoff currently accepts PNG/JPEG only", 422)
    if not 1 <= width <= 8192 or not 1 <= height <= 8192 or width * height > 20000000:
        raise AppError("IMAGE_DIMENSIONS", "Vision image dimensions exceed policy", 422)
    return width, height
