import datetime as dt

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Generation(Base):
    __tablename__ = 'generations'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    carousel_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey('carousels.id', ondelete='CASCADE'))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default='queued')
    tokens_spent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=dt.datetime.utcnow)

    carousel = relationship('Carousel', back_populates='generations')
