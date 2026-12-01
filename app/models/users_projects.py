# AUTO-GENERATED FILE - DO NOT EDIT

from typing import Optional
import datetime
import decimal
import uuid
from sqlalchemy import BigInteger, Boolean, CHAR, CheckConstraint, DateTime, ForeignKeyConstraint, Identity, Index, Integer, Numeric, PrimaryKeyConstraint, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from .base import Base


class UsersProjects(Base):
    __tablename__ = 'users_projects'
    __table_args__ = (ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE', name='users_projects_project_id_fkey'), ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE', name='users_projects_user_id_fkey'), PrimaryKeyConstraint('user_id', 'project_id', name='users_projects_pkey'))
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    project_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    role: Mapped[str] = mapped_column(String(255), nullable=False, server_default=text("'member'::character varying"))
    joined_at: Mapped[datetime.datetime] = mapped_column(DateTime(True), nullable=False, server_default=text('now()'))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text('true'))
    project: Mapped['Projects'] = relationship('Projects', back_populates='users_projects')
    user: Mapped['Users'] = relationship('Users', back_populates='users_projects')
