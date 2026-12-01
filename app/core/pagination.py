"""
Reusable FastAPI + SQLAlchemy pagination utilities.

Standalone module: copy this single file into another project.
Depends only on: fastapi, pydantic, sqlalchemy.
"""

from __future__ import annotations

from math import ceil
from typing import Generic, TypeVar

from fastapi import Query
from pydantic import BaseModel, Field
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

T = TypeVar("T")

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


class PaginationParams(BaseModel):
    """Query params used by every list endpoint."""

    page: int = Field(default=1, ge=1, description="Page number (1-based)")
    page_size: int = Field(
        default=DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
        description=f"Items per page (max {MAX_PAGE_SIZE})",
    )

    @property
    def offset(self) -> int:
        """SQL OFFSET derived from page and page_size."""
        return (self.page - 1) * self.page_size


class PageMeta(BaseModel):
    """Pagination metadata returned with every paginated list."""

    page: int
    page_size: int
    total_items: int
    total_pages: int
    has_next: bool
    has_previous: bool


class PaginatedResponse(BaseModel, Generic[T]):
    """
    Standard list envelope used in production APIs.

    Example:
        PaginatedResponse[UserResponse]
    """

    items: list[T]
    meta: PageMeta

    @classmethod
    def create(
        cls,
        items: list[T],
        *,
        page: int,
        page_size: int,
        total_items: int,
    ) -> PaginatedResponse[T]:
        """Build a paginated response with computed meta fields."""
        total_pages = ceil(total_items / page_size) if page_size else 0
        return cls(
            items=items,
            meta=PageMeta(
                page=page,
                page_size=page_size,
                total_items=total_items,
                total_pages=total_pages,
                has_next=page < total_pages,
                has_previous=page > 1 and total_items > 0,
            ),
        )


def get_pagination(
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    page_size: int = Query(
        DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
        description=f"Items per page (max {MAX_PAGE_SIZE})",
    ),
) -> PaginationParams:
    """FastAPI dependency that reads page / page_size from query params."""
    return PaginationParams(page=page, page_size=page_size)


def paginate(
    db: Session,
    stmt: Select,
    pagination: PaginationParams,
) -> PaginatedResponse:
    """
    Apply offset/limit pagination to a SQLAlchemy select statement.

    - Caps page size via PaginationParams
    - Uses a separate COUNT query for meta.total_items
    - Returns items for the requested page only
    """
    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total_items = db.scalar(count_stmt) or 0

    items = db.scalars(
        stmt.offset(pagination.offset).limit(pagination.page_size)
    ).all()

    return PaginatedResponse.create(
        list(items),
        page=pagination.page,
        page_size=pagination.page_size,
        total_items=total_items,
    )
