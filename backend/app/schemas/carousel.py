import datetime as dt
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import ORMModel


class DesignSettings(BaseModel):
    template: Literal['Classic', 'Bold', 'Minimal'] = 'Classic'
    layout: Literal['text_top', 'text_bottom', 'center', 'sides'] = 'text_top'
    tone: Literal['light', 'color', 'halftone', 'dark'] = 'light'
    background_type: Literal['color', 'asset'] = 'color'
    background_color: str = '#ffffff'
    background_asset_url: str | None = None
    background_assets: list[str] = Field(default_factory=list)
    slide_overrides: dict[str, dict[str, Any]] = Field(default_factory=dict)
    darken: bool = False
    padding: int = Field(default=24, ge=0, le=200)
    alignment: Literal['left', 'center', 'right'] = 'left'
    show_header: bool = True
    show_footer: bool = True
    header_text: str = ''
    footer_text: str = ''
    font_family: str | None = None
    title_font_family: str | None = None
    body_font_family: str | None = None
    title_size: int = Field(default=48, ge=24, le=140)
    body_size: int = Field(default=26, ge=18, le=100)
    text_color: str = '#111111'
    title_color: str | None = None
    body_color: str | None = None


class CarouselCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    source_type: Literal['text', 'video']
    source_payload: dict[str, Any]
    slides_count: int = Field(default=7, ge=3, le=12)
    language: str = Field(default='ru', min_length=2, max_length=8)
    style_hint: str = Field(default='', max_length=800)


class CarouselUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    source_payload: dict[str, Any] | None = None
    slides_count: int | None = Field(default=None, ge=3, le=12)
    language: str | None = Field(default=None, min_length=2, max_length=8)
    style_hint: str | None = Field(default=None, max_length=800)
    status: Literal['draft', 'generating', 'ready', 'failed'] | None = None


class CarouselOut(ORMModel):
    id: UUID
    title: str
    source_type: str
    source_payload: dict[str, Any]
    slides_count: int
    language: str
    style_hint: str
    status: str
    design_settings: dict[str, Any]
    created_at: dt.datetime


class DesignUpdate(BaseModel):
    template: Literal['Classic', 'Bold', 'Minimal'] | None = None
    layout: Literal['text_top', 'text_bottom', 'center', 'sides'] | None = None
    tone: Literal['light', 'color', 'halftone', 'dark'] | None = None
    background_type: Literal['color', 'asset'] | None = None
    background_color: str | None = None
    background_asset_url: str | None = None
    background_assets: list[str] | None = None
    darken: bool | None = None
    padding: int | None = Field(default=None, ge=0, le=200)
    alignment: Literal['left', 'center', 'right'] | None = None
    show_header: bool | None = None
    show_footer: bool | None = None
    header_text: str | None = Field(default=None, max_length=180)
    footer_text: str | None = Field(default=None, max_length=180)
    font_family: str | None = None
    title_font_family: str | None = None
    body_font_family: str | None = None
    title_size: int | None = Field(default=None, ge=24, le=140)
    body_size: int | None = Field(default=None, ge=18, le=100)
    text_color: str | None = None
    title_color: str | None = None
    body_color: str | None = None
    slide_id: int | None = Field(default=None, ge=1)
    apply_to_all: bool = False

    @field_validator('background_color')
    @classmethod
    def validate_hex(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if len(value) not in (4, 7) or not value.startswith('#'):
            raise ValueError('background_color must be hex color, e.g. #fff or #ffffff')
        return value

    @field_validator('text_color')
    @classmethod
    def validate_text_hex(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if len(value) not in (4, 7) or not value.startswith('#'):
            raise ValueError('text_color must be hex color, e.g. #fff or #ffffff')
        return value

    @field_validator('title_color')
    @classmethod
    def validate_title_hex(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if len(value) not in (4, 7) or not value.startswith('#'):
            raise ValueError('title_color must be hex color, e.g. #fff or #ffffff')
        return value

    @field_validator('body_color')
    @classmethod
    def validate_body_hex(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if len(value) not in (4, 7) or not value.startswith('#'):
            raise ValueError('body_color must be hex color, e.g. #fff or #ffffff')
        return value

    @field_validator('background_assets')
    @classmethod
    def validate_background_assets(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return value
        if len(value) > 10:
            raise ValueError('background_assets supports up to 10 images')
        return value
