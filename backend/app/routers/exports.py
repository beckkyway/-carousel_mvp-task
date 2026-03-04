from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.database import SessionLocal
from app.core.redis import set_status
from app.models.carousel import Carousel
from app.models.export import Export
from app.schemas.export import ExportCreate, ExportOut
from app.services.export_service import export_service


router = APIRouter(prefix='/exports', tags=['exports'])


@router.post('', response_model=ExportOut, status_code=201)
async def create_export(
    payload: ExportCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> Export:
    carousel = await db.get(Carousel, payload.carousel_id)
    if not carousel:
        raise HTTPException(status_code=404, detail='Carousel not found')

    export = Export(carousel_id=payload.carousel_id, status='queued')
    db.add(export)
    await db.commit()
    await db.refresh(export)
    await set_status(f'export:{export.id}', 'queued')

    background_tasks.add_task(export_service.run_export, export.id, payload.format, payload.slide_ids, payload.as_zip)
    return export


@router.get('/{export_id}', response_model=ExportOut)
async def get_export(export_id: int, db: AsyncSession = Depends(get_db)) -> Export:
    record = await db.get(Export, export_id)
    if not record:
        raise HTTPException(status_code=404, detail='Export not found')
    return record


@router.get('/{export_id}/stream')
async def stream_export(export_id: int):
    async def event_stream():
        import asyncio
        import json

        last = None
        for _ in range(300):
            async with SessionLocal() as db:
                export = await db.get(Export, export_id)
                if not export:
                    yield 'event: error\ndata: {"status":"failed","error":"Export not found"}\n\n'
                    return
                if export.status != last:
                    payload = json.dumps({'status': export.status, 'error': export.error, 'file_url': export.file_url})
                    yield f'data: {payload}\n\n'
                    last = export.status
                if export.status in {'done', 'failed'}:
                    return
            await asyncio.sleep(1)

    return StreamingResponse(event_stream(), media_type='text/event-stream')
