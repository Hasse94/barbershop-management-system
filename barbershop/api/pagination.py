"""Pagination: long lists are sent one page at a time.

Used like this:  ?limit=50&offset=0
limit is how many items you get, offset is how many to skip first.
"""

from typing import Annotated, Generic, TypeVar

from fastapi import Query
from pydantic import BaseModel

DEFAULT_LIMIT = 50
MAX_LIMIT = 100
MAX_OFFSET = 1_000_000  # Stops huge numbers from reaching the database

LimitParam = Annotated[int, Query(ge=1, le=MAX_LIMIT)]
OffsetParam = Annotated[int, Query(ge=0, le=MAX_OFFSET)]

Item = TypeVar("Item")


class Page(BaseModel, Generic[Item]):
    """One page of a list, and how long the whole list is."""

    items: list[Item]
    total: int
    limit: int
    offset: int
