from fastapi import HTTPException
from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models.user import User


settings = get_settings()


async def ensure_api_key(path: str, api_key: str | None) -> None:
    if not settings.auth_required:
        return
    if path in {'/health', '/docs', '/openapi.json'}:
        return
    if not path.startswith(settings.api_prefix):
        return
    if not api_key:
        raise HTTPException(status_code=401, detail='Missing API key')

    async with SessionLocal() as db:
        row = await db.execute(select(User).where(User.api_key == api_key))
        user = row.scalar_one_or_none()
        if not user:
            raise HTTPException(status_code=401, detail='Invalid API key')
