import uuid

from sqlalchemy import ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Slide(Base):
    __tablename__ = 'slides'
    __table_args__ = (UniqueConstraint('carousel_id', 'order', name='uq_slides_carousel_order'),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    carousel_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('carousels.id', ondelete='CASCADE'))
    order: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    footer: Mapped[str] = mapped_column(String(180), nullable=False, default='')

    carousel = relationship('Carousel', back_populates='slides')
