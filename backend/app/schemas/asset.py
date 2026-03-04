from pydantic import BaseModel

from app.schemas.common import ORMModel


class AssetOut(ORMModel):
    id: int
    file_url: str
    type: str
