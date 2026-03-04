import datetime as dt
import uuid

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Carousel(Base):
    __tablename__ = 'carousels'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    slides_count: Mapped[int] = mapped_column(Integer, nullable=False, default=7)
    language: Mapped[str] = mapped_column(String(32), nullable=False, default='ru')
    style_hint: Mapped[str] = mapped_column(Text, nullable=False, default='')
    status: Mapped[str] = mapped_column(String(32), nullable=False, default='draft')
    design_settings: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=dt.datetime.utcnow)

    slides = relationship('Slide', back_populates='carousel', cascade='all, delete-orphan')
    generations = relationship('Generation', back_populates='carousel', cascade='all, delete-orphan')
    exports = relationship('Export', back_populates='carousel', cascade='all, delete-orphan')
