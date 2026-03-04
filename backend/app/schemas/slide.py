from pydantic import BaseModel, Field
from uuid import UUID

from app.schemas.common import ORMModel


class SlideOut(ORMModel):
    id: int
    carousel_id: UUID
    order: int
    title: str
    body: str
    footer: str


class SlideUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=180)
    body: str | None = Field(default=None, min_length=1, max_length=1200)
    footer: str | None = Field(default=None, max_length=180)


class SlideReorderItem(BaseModel):
    id: int
    order: int = Field(ge=1)


class SlideReorderRequest(BaseModel):
    items: list[SlideReorderItem]
