import datetime as dt
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseModel):
    message: str


class Timestamped(BaseModel):
    created_at: dt.datetime


class UUIDResource(BaseModel):
    id: UUID
