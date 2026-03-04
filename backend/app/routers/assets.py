from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.asset import Asset
from app.schemas.asset import AssetOut
from app.services.storage_service import storage_service


router = APIRouter(prefix='/assets', tags=['assets'])


@router.post('/upload', response_model=AssetOut, status_code=201)
async def upload_asset(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> Asset:
    if not file.content_type:
        raise HTTPException(status_code=400, detail='Content type is required')
    is_image = file.content_type.startswith('image/')
    is_video = file.content_type.startswith('video/')
    if not (is_image or is_video):
        raise HTTPException(status_code=400, detail='Only image/video files are allowed')

    content = await file.read()
    max_size = 10 * 1024 * 1024 if is_image else 100 * 1024 * 1024
    if len(content) > max_size:
        if is_image:
            raise HTTPException(status_code=400, detail='Image is too large (max 10MB)')
        raise HTTPException(status_code=400, detail='Video is too large (max 100MB)')

    prefix = 'assets/backgrounds' if is_image else 'assets/videos'
    asset_type = 'background' if is_image else 'video'
    uploaded = storage_service.upload_bytes(content, file.content_type, prefix, file.filename)
    asset = Asset(file_url=uploaded.file_url, type=asset_type)
    db.add(asset)
    await db.commit()
    await db.refresh(asset)
    return asset
