from app.routers.assets import router as assets_router
from app.routers.carousels import router as carousels_router
from app.routers.design import router as design_router
from app.routers.exports import router as exports_router
from app.routers.generations import router as generations_router
from app.routers.slides import router as slides_router

__all__ = [
    'assets_router',
    'carousels_router',
    'design_router',
    'exports_router',
    'generations_router',
    'slides_router',
]
