from sqlalchemy import Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class AppMetadata(Base):
    """Facts about this installation. Holds no business data."""

    __tablename__ = "app_metadata"

    key: Mapped[str] = mapped_column(Text, primary_key=True)
    value: Mapped[str] = mapped_column(Text)
