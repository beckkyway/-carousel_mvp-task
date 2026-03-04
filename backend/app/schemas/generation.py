import datetime as dt
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class GenerationCreate(BaseModel):
    carousel_id: UUID


class GenerationEstimateOut(BaseModel):
    estimated_tokens: int


class GenerationOut(ORMModel):
    id: int
    carousel_id: UUID
    status: str
    tokens_spent: int
    error: str | None
    created_at: dt.datetime


class LLMSlide(BaseModel):
    order: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=180)
    body: str = Field(min_length=1, max_length=1200)
    footer: str = Field(default='', max_length=180)


class LLMSlidesResponse(BaseModel):
    slides: list[LLMSlide]
