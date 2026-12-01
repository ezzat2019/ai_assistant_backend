# AUTO-GENERATED FILE - DO NOT EDIT

from typing import Optional
import datetime
import decimal
import uuid
from sqlalchemy import BigInteger, Boolean, CHAR, CheckConstraint, DateTime, ForeignKeyConstraint, Identity, Index, Integer, Numeric, PrimaryKeyConstraint, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from .base import Base


class Conversations(Base):
    __tablename__ = 'conversations'
    __table_args__ = (ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE', name='fk'), PrimaryKeyConstraint('id', name='conversations_pkey'), Index('idx_conversations_settings_gin', 'settings', postgresql_using='gin'), Index('idx_conversations_user_created', 'user_id', 'created_at'))
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True, start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False, server_default=text('now()'))
    settings: Mapped[Optional[object]] = mapped_column(JSONB)
    user: Mapped['Users'] = relationship('Users', back_populates='conversations')
    messages: Mapped[list['Messages']] = relationship('Messages', back_populates='conversation')
