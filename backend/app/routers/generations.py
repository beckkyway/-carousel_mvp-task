from uuid import UUID

import json
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.database import SessionLocal
from app.core.redis import set_status
from app.models.carousel import Carousel
from app.models.generation import Generation
from app.schemas.generation import GenerationCreate, GenerationEstimateOut, GenerationOut
from app.services.generation_service import generation_service


router = APIRouter(prefix='/generations', tags=['generations'])


@router.post('', response_model=GenerationOut, status_code=201)
async def create_generation(
    payload: GenerationCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> Generation:
    carousel = await db.get(Carousel, payload.carousel_id)
    if not carousel:
        raise HTTPException(status_code=404, detail='Carousel not found')

    generation = Generation(carousel_id=payload.carousel_id, status='queued', tokens_spent=0)
    db.add(generation)
    await db.commit()
    await db.refresh(generation)
    await set_status(f'generation:{generation.id}', 'queued')

    background_tasks.add_task(generation_service.run_generation, generation.id)
    return generation


@router.get('/estimate', response_model=GenerationEstimateOut)
async def estimate_generation_tokens(
    carousel_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
) -> GenerationEstimateOut:
    carousel = await db.get(Carousel, carousel_id)
    if not carousel:
        raise HTTPException(status_code=404, detail='Carousel not found')
    estimated_tokens = generation_service.estimate_tokens_for_carousel(carousel)
    return GenerationEstimateOut(estimated_tokens=estimated_tokens)


@router.get('/carousel/{carousel_id}', response_model=list[GenerationOut])
async def list_generations_by_carousel(carousel_id: UUID, db: AsyncSession = Depends(get_db)) -> list[Generation]:
    query = select(Generation).where(Generation.carousel_id == carousel_id).order_by(Generation.id.desc())
    return list((await db.execute(query)).scalars().all())


@router.get('/{generation_id}/stream')
async def stream_generation(generation_id: int):
    async def event_stream():
        last = None
        for _ in range(300):
            async with SessionLocal() as db:
                generation = await db.get(Generation, generation_id)
                if not generation:
                    yield 'event: error\ndata: {"status":"failed","error":"Generation not found"}\n\n'
                    return
                if generation.status != last:
                    payload = json.dumps({'status': generation.status, 'error': generation.error})
                    yield f'data: {payload}\n\n'
                    last = generation.status
                if generation.status in {'done', 'failed'}:
                    return
            await __import__('asyncio').sleep(1)

    return StreamingResponse(event_stream(), media_type='text/event-stream')


@router.get('/{generation_id}', response_model=GenerationOut)
async def get_generation(generation_id: int, db: AsyncSession = Depends(get_db)) -> Generation:
    generation = await db.get(Generation, generation_id)
    if not generation:
        raise HTTPException(status_code=404, detail='Generation not found')
    return generation
