from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.carousel import Carousel
from app.schemas.carousel import CarouselCreate, CarouselOut, CarouselUpdate, DesignSettings
from app.services.figma_service import figma_service


router = APIRouter(prefix='/carousels', tags=['carousels'])


@router.get('', response_model=list[CarouselOut])
async def list_carousels(
    status: str | None = Query(default=None),
    lang: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> list[Carousel]:
    query = select(Carousel)
    if status:
        query = query.where(Carousel.status == status)
    if lang:
        query = query.where(Carousel.language == lang)
    query = query.order_by(Carousel.created_at.desc()).limit(limit).offset(offset)
    return list((await db.execute(query)).scalars().all())


@router.post('', response_model=CarouselOut, status_code=201)
async def create_carousel(payload: CarouselCreate, db: AsyncSession = Depends(get_db)) -> Carousel:
    default_design = DesignSettings().model_dump()
    try:
        figma_default = await figma_service.get_design_overrides('Classic')
        for key, value in figma_default.items():
            if value is not None:
                default_design[key] = value
    except Exception:  # noqa: BLE001
        pass

    carousel = Carousel(
        title=payload.title,
        source_type=payload.source_type,
        source_payload=payload.source_payload,
        slides_count=payload.slides_count,
        language=payload.language,
        style_hint=payload.style_hint,
        status='draft',
        design_settings=default_design,
    )
    db.add(carousel)
    await db.commit()
    await db.refresh(carousel)
    return carousel


@router.get('/{carousel_id}', response_model=CarouselOut)
async def get_carousel(carousel_id: UUID, db: AsyncSession = Depends(get_db)) -> Carousel:
    carousel = await db.get(Carousel, carousel_id)
    if not carousel:
        raise HTTPException(status_code=404, detail='Carousel not found')
    return carousel


@router.patch('/{carousel_id}', response_model=CarouselOut)
async def update_carousel(
    carousel_id: UUID,
    payload: CarouselUpdate,
    db: AsyncSession = Depends(get_db),
) -> Carousel:
    carousel = await db.get(Carousel, carousel_id)
    if not carousel:
        raise HTTPException(status_code=404, detail='Carousel not found')

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(carousel, key, value)

    await db.commit()
    await db.refresh(carousel)
    return carousel
