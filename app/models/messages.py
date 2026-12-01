# AUTO-GENERATED FILE - DO NOT EDIT

from typing import Optional
import datetime
import decimal
import uuid
from sqlalchemy import BigInteger, Boolean, CHAR, CheckConstraint, DateTime, ForeignKeyConstraint, Identity, Index, Integer, Numeric, PrimaryKeyConstraint, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from .base import Base


class Messages(Base):
    __tablename__ = 'messages'
    __table_args__ = (ForeignKeyConstraint(['conversation_id'], ['conversations.id'], ondelete='CASCADE', name='messages_conversation_id_fkey'), ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE', name='messages_user_id_fkey'), PrimaryKeyConstraint('id', name='messages_pkey'))
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True, start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True, autoincrement=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False, server_default=text("'user'::character varying"))
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False, server_default=text('now()'))
    conversation_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    conversation: Mapped['Conversations'] = relationship('Conversations', back_populates='messages')
    user: Mapped['Users'] = relationship('Users', back_populates='messages')
