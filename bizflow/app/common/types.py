"""Common type aliases and custom types.

Centralize type definitions to avoid duplication and improve readability.
"""
from decimal import Decimal
from typing import TypeAlias
from uuid import UUID

# Primary key type used across all models
PrimaryKey: TypeAlias = UUID

# Monetary amount type - always use Decimal, never float
Money: TypeAlias = Decimal

# Common string types
Email: TypeAlias = str
PhoneNumber: TypeAlias = str
Slug: TypeAlias = str

# JSON-compatible types
JSONValue: TypeAlias = (
    str | int | float | bool | None | dict[str, "JSONValue"] | list["JSONValue"]
)