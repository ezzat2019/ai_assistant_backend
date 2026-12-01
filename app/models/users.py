# AUTO-GENERATED FILE - DO NOT EDIT

from typing import Optional
import datetime
import decimal
import uuid
from sqlalchemy import BigInteger, Boolean, CHAR, CheckConstraint, DateTime, ForeignKeyConstraint, Identity, Index, Integer, Numeric, PrimaryKeyConstraint, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from .base import Base


class Users(Base):
    __tablename__ = 'users'
    __table_args__ = (PrimaryKeyConstraint('id', name='users_pkey'), UniqueConstraint('email', name='users_email_key'))
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True, start=1, increment=1, minvalue=1, maxvalue=9223372036854775807, cycle=False, cache=1), primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False, server_default=text('now()'))
    conversations: Mapped[list['Conversations']] = relationship('Conversations', back_populates='user')
    password_reset_tokens: Mapped[list['PasswordResetTokens']] = relationship('PasswordResetTokens', back_populates='user')
    user_profiles: Mapped['UserProfiles'] = relationship('UserProfiles', uselist=False, back_populates='user')
    user_sessions: Mapped[list['UserSessions']] = relationship('UserSessions', back_populates='user')
    users_projects: Mapped[list['UsersProjects']] = relationship('UsersProjects', back_populates='user')
    messages: Mapped[list['Messages']] = relationship('Messages', back_populates='user')
