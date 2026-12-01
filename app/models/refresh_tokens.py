# AUTO-GENERATED FILE - DO NOT EDIT

from typing import Optional
import datetime
import decimal
import uuid
from sqlalchemy import BigInteger, Boolean, CHAR, CheckConstraint, DateTime, ForeignKeyConstraint, Identity, Index, Integer, Numeric, PrimaryKeyConstraint, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from .base import Base


class RefreshTokens(Base):
    __tablename__ = 'refresh_tokens'
    __table_args__ = (ForeignKeyConstraint(['parent_id'], ['refresh_tokens.id'], ondelete='SET NULL', name='refresh_tokens_parent_id_fkey'), ForeignKeyConstraint(['replaced_by_id'], ['refresh_tokens.id'], ondelete='SET NULL', name='refresh_tokens_replaced_by_id_fkey'), ForeignKeyConstraint(['session_id'], ['user_sessions.id'], ondelete='CASCADE', name='refresh_tokens_session_id_fkey'), PrimaryKeyConstraint('id', name='refresh_tokens_pkey'), UniqueConstraint('token_hash', name='refresh_tokens_token_hash_key'), Index('idx_refresh_tokens_parent_id', 'parent_id'), Index('idx_refresh_tokens_session_id', 'session_id'))
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    token_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False, server_default=text('now()'))
    expires_at: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False)
    parent_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    replaced_by_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    used_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(True))
    parent: Mapped[Optional['RefreshTokens']] = relationship('RefreshTokens', remote_side=[id], foreign_keys=[parent_id], back_populates='parent_reverse')
    parent_reverse: Mapped[list['RefreshTokens']] = relationship('RefreshTokens', remote_side=[parent_id], foreign_keys=[parent_id], back_populates='parent')
    replaced_by: Mapped[Optional['RefreshTokens']] = relationship('RefreshTokens', remote_side=[id], foreign_keys=[replaced_by_id], back_populates='replaced_by_reverse')
    replaced_by_reverse: Mapped[list['RefreshTokens']] = relationship('RefreshTokens', remote_side=[replaced_by_id], foreign_keys=[replaced_by_id], back_populates='replaced_by')
    session: Mapped['UserSessions'] = relationship('UserSessions', back_populates='refresh_tokens')
