import datetime as dt
from uuid import UUID

from pydantic import BaseModel
from pydantic import Field

from app.schemas.common import ORMModel


class ExportCreate(BaseModel):
    carousel_id: UUID
    format: str = Field(default='png', pattern='^(png|jpg|webp)$')
    slide_ids: list[int] | None = None
    as_zip: bool = True


class ExportOut(ORMModel):
    id: int
    carousel_id: UUID
    status: str
    file_url: str | None
    error: str | None
    created_at: dt.datetime
