from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.carousel import Carousel
from app.schemas.carousel import CarouselOut, DesignSettings, DesignUpdate
from app.services.figma_service import figma_service


router = APIRouter(prefix='/carousels/{carousel_id}/design', tags=['design'])


@router.patch('', response_model=CarouselOut)
async def update_design(
    carousel_id: UUID,
    payload: DesignUpdate,
    db: AsyncSession = Depends(get_db),
) -> Carousel:
    carousel = await db.get(Carousel, carousel_id)
    if not carousel:
        raise HTTPException(status_code=404, detail='Carousel not found')

    current = DesignSettings(**(carousel.design_settings or {})).model_dump()
    incoming = payload.model_dump(exclude_unset=True)
    incoming.pop('apply_to_all', None)

    template_name = incoming.get('template') or current.get('template')
    if template_name:
        try:
            figma_overrides = await figma_service.get_design_overrides(template_name)
        except Exception:  # noqa: BLE001
            figma_overrides = {}
        for key, value in figma_overrides.items():
            if value is not None and key not in incoming:
                incoming[key] = value

    current.update(incoming)
    carousel.design_settings = current

    await db.commit()
    await db.refresh(carousel)
    return carousel


@router.get('/templates')
async def get_design_templates() -> dict[str, dict]:
    try:
        templates = await figma_service.get_template_styles()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f'Figma fetch failed: {exc}') from exc
    return templates
