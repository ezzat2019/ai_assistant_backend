# AUTO-GENERATED FILE - DO NOT EDIT

from typing import Optional
import datetime
import decimal
import uuid
from sqlalchemy import BigInteger, Boolean, CHAR, CheckConstraint, DateTime, ForeignKeyConstraint, Identity, Index, Integer, Numeric, PrimaryKeyConstraint, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from .base import Base


class PasswordResetTokens(Base):
    __tablename__ = 'password_reset_tokens'
    __table_args__ = (CheckConstraint('attempts >= 0', name='password_reset_tokens_attempts_nonneg'), ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE', name='password_reset_tokens_user_id_fkey'), PrimaryKeyConstraint('id', name='password_reset_tokens_pkey'), Index('idx_password_reset_tokens_user_active', 'user_id', postgresql_where='(used_at IS NULL)'), Index('idx_password_reset_tokens_user_id', 'user_id'))
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    code_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False, server_default=text('now()'))
    expires_at: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('0'))
    used_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    user: Mapped['Users'] = relationship('Users', back_populates='password_reset_tokens')
