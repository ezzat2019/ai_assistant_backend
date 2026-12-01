# AUTO-GENERATED FILE - DO NOT EDIT

from typing import Optional
import datetime
import decimal
import uuid
from sqlalchemy import BigInteger, Boolean, CHAR, CheckConstraint, DateTime, ForeignKeyConstraint, Identity, Index, Integer, Numeric, PrimaryKeyConstraint, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from .base import Base


class UserSessions(Base):
    __tablename__ = 'user_sessions'
    __table_args__ = (ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE', name='user_sessions_user_id_fkey'), PrimaryKeyConstraint('id', name='user_sessions_pkey'), Index('idx_user_sessions_user_active', 'user_id', postgresql_where='(revoked_at IS NULL)'), Index('idx_user_sessions_user_id', 'user_id'))
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('gen_random_uuid()'))
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False, server_default=text('now()'))
    last_used_at: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False, server_default=text('now()'))
    idle_expires_at: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False)
    absolute_expires_at: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False)
    device_name: Mapped[Optional[str]] = mapped_column(String(255))
    user_agent: Mapped[Optional[str]] = mapped_column(Text)
    revoked_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    revoke_reason: Mapped[Optional[str]] = mapped_column(String(255))
    user: Mapped['Users'] = relationship('Users', back_populates='user_sessions')
    refresh_tokens: Mapped[list['RefreshTokens']] = relationship('RefreshTokens', back_populates='session')
