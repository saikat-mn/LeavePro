from math import ceil
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field


T = TypeVar("T")


class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    meta: PaginationMeta


def get_skip_take(page: int, page_size: int) -> tuple[int, int]:
    safe_page = max(1, page)
    safe_size = min(max(1, page_size), 100)
    return (safe_page - 1) * safe_size, safe_size


def build_meta(total: int, page: int, page_size: int) -> PaginationMeta:
    safe_page = max(1, page)
    safe_size = min(max(1, page_size), 100)
    total_pages = max(1, ceil(total / safe_size)) if total > 0 else 1
    return PaginationMeta(
        page=safe_page,
        page_size=safe_size,
        total=total,
        total_pages=total_pages,
    )
