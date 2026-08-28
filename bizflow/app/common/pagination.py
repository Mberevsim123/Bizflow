"""Pagination utilities for API responses.

Provides offset-based pagination with consistent response structures.
Cursor-based pagination can be added for large datasets later.
"""
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


class PaginationParams(BaseModel):
    """Standard pagination query parameters.

    Usage in FastAPI:
        @router.get("/items")
        async def list_items(
            pagination: Annotated[PaginationParams, Depends()]
        ):
            ...
    """

    page: int = Field(default=1, ge=1, description="Page number (1-indexed)")
    page_size: int = Field(
        default=DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
        description="Number of items per page",
    )

    @property
    def offset(self) -> int:
        """Calculate the SQL OFFSET value."""
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        """Return the SQL LIMIT value."""
        return self.page_size


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard paginated API response wrapper.

    Attributes:
        items: List of items for the current page.
        total: Total number of items across all pages.
        page: Current page number.
        page_size: Number of items per page.
        pages: Total number of pages.
        has_next: Whether a next page exists.
        has_prev: Whether a previous page exists.
    """

    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int
    has_next: bool
    has_prev: bool

    @classmethod
    def create(
        cls,
        items: list[T],
        total: int,
        pagination: PaginationParams,
    ) -> "PaginatedResponse[T]":
        """Create a paginated response from query results.

        Args:
            items: The items for the current page.
            total: Total count of all items.
            pagination: The pagination parameters used.

        Returns:
            A populated PaginatedResponse.
        """
        pages = (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1
        return cls(
            items=items,
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            pages=pages,
            has_next=pagination.page < pages,
            has_prev=pagination.page > 1,
        )