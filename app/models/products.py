# AUTO-GENERATED FILE - DO NOT EDIT

from typing import Optional
import datetime
import decimal
import uuid
from sqlalchemy import BigInteger, Boolean, CHAR, CheckConstraint, DateTime, ForeignKeyConstraint, Identity, Index, Integer, Numeric, PrimaryKeyConstraint, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from .base import Base


class Products(Base):
    __tablename__ = 'products'
    __table_args__ = (CheckConstraint('price::double precision > 0::double precision', name='chk_price_positive'), PrimaryKeyConstraint('id', name='products_pkey'))
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True, start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    price: Mapped[decimal.Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False, server_default=text('now()'))
