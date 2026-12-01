# AUTO-GENERATED FILE - DO NOT EDIT

from typing import Optional
import datetime
import decimal
import uuid
from sqlalchemy import BigInteger, Boolean, CHAR, CheckConstraint, DateTime, ForeignKeyConstraint, Identity, Index, Integer, Numeric, PrimaryKeyConstraint, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from .base import Base


class UserProfiles(Base):
    __tablename__ = 'user_profiles'
    __table_args__ = (ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE', name='user_profiles_user_id_fkey'), PrimaryKeyConstraint('id', name='user_profiles_pkey'), UniqueConstraint('user_id', name='user_profiles_user_id_key'))
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True, start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    phone: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    user: Mapped['Users'] = relationship('Users', back_populates='user_profiles')
