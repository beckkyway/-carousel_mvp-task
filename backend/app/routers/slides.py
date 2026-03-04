from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.carousel import Carousel
from app.models.slide import Slide
from app.schemas.slide import SlideOut, SlideReorderRequest, SlideUpdate


router = APIRouter(prefix='/carousels/{carousel_id}/slides', tags=['slides'])


@router.get('', response_model=list[SlideOut])
async def list_slides(carousel_id: UUID, db: AsyncSession = Depends(get_db)) -> list[Slide]:
    carousel = await db.get(Carousel, carousel_id)
    if not carousel:
        raise HTTPException(status_code=404, detail='Carousel not found')

    query = select(Slide).where(Slide.carousel_id == carousel_id).order_by(Slide.order.asc())
    return list((await db.execute(query)).scalars().all())


@router.patch('/{slide_id}', response_model=SlideOut)
async def update_slide(
    carousel_id: UUID,
    slide_id: int,
    payload: SlideUpdate,
    db: AsyncSession = Depends(get_db),
) -> Slide:
    slide = await db.get(Slide, slide_id)
    if not slide or str(slide.carousel_id) != str(carousel_id):
        raise HTTPException(status_code=404, detail='Slide not found')

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(slide, key, value)

    await db.commit()
    await db.refresh(slide)
    return slide


@router.post('/reorder', response_model=list[SlideOut])
async def reorder_slides(
    carousel_id: UUID,
    payload: SlideReorderRequest,
    db: AsyncSession = Depends(get_db),
) -> list[Slide]:
    carousel = await db.get(Carousel, carousel_id)
    if not carousel:
        raise HTTPException(status_code=404, detail='Carousel not found')

    existing = (
        (
            await db.execute(
                select(Slide).where(Slide.carousel_id == carousel_id)
            )
        )
        .scalars()
        .all()
    )
    by_id = {item.id: item for item in existing}
    for row in payload.items:
        slide = by_id.get(row.id)
        if not slide:
            continue
        slide.order = row.order + 1000

    await db.flush()

    for row in payload.items:
        slide = by_id.get(row.id)
        if not slide:
            continue
        slide.order = row.order

    await db.commit()
    query = select(Slide).where(Slide.carousel_id == carousel_id).order_by(Slide.order.asc())
    return list((await db.execute(query)).scalars().all())
