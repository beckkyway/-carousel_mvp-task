import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.auth import ensure_api_key
from app.core.config import get_settings
from app.core.observability import finish_request, snapshot_metrics, start_request
from app.core.redis import redis_client
from app.routers import (
    assets_router,
    carousels_router,
    design_router,
    exports_router,
    generations_router,
    slides_router,
)
from app.services.storage_service import storage_service


settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    storage_service.ensure_bucket()
    yield
    await redis_client.aclose()


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(',') if origin.strip()],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(carousels_router, prefix=settings.api_prefix)
app.include_router(generations_router, prefix=settings.api_prefix)
app.include_router(slides_router, prefix=settings.api_prefix)
app.include_router(design_router, prefix=settings.api_prefix)
app.include_router(assets_router, prefix=settings.api_prefix)
app.include_router(exports_router, prefix=settings.api_prefix)


@app.middleware('http')
async def request_middleware(request, call_next):
    started = time.perf_counter()
    request_id = start_request(request.url.path)
    api_key = request.headers.get('x-api-key') or request.query_params.get('api_key')
    try:
        await ensure_api_key(request.url.path, api_key)
        response = await call_next(request)
        is_error = response.status_code >= 500
    except HTTPException as exc:
        is_error = True
        response = JSONResponse(status_code=exc.status_code, content={'detail': exc.detail})
    except Exception:
        is_error = True
        response = JSONResponse(status_code=500, content={'detail': 'Internal server error'})
    finish_request(started, is_error=is_error)
    response.headers['X-Request-ID'] = request_id
    return response


@app.get('/health')
async def health() -> dict[str, str]:
    return {'status': 'ok'}


@app.get('/metrics')
async def metrics() -> dict:
    return snapshot_metrics()
