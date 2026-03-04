import datetime as dt

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Export(Base):
    __tablename__ = 'exports'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    carousel_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey('carousels.id', ondelete='CASCADE'))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default='queued')
    file_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=dt.datetime.utcnow)

    carousel = relationship('Carousel', back_populates='exports')
