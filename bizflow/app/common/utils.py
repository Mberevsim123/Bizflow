"""Common utility functions.

Small, focused helper functions used across multiple modules.
"""
import re
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4


def generate_uuid() -> UUID:
    """Generate a new random UUID v4.

    Returns:
        A new UUID instance.
    """
    return uuid4()


def utc_now() -> datetime:
    """Get the current UTC datetime.

    Returns:
        Timezone-aware datetime in UTC.
    """
    return datetime.now(timezone.utc)


def to_camel_case(snake_str: str) -> str:
    """Convert a snake_case string to camelCase.

    Args:
        snake_str: The snake_case string to convert.

    Returns:
        The camelCase equivalent.
    """
    components = snake_str.split("_")
    return components[0] + "".join(word.capitalize() for word in components[1:])


def to_snake_case(camel_str: str) -> str:
    """Convert a camelCase or PascalCase string to snake_case.

    Args:
        camel_str: The camelCase string to convert.

    Returns:
        The snake_case equivalent.
    """
    # Handle PascalCase by inserting underscore before uppercase letters
    s1 = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", camel_str)
    return re.sub("([a-z0-9])([A-Z])", r"\1_\2", s1).lower()


def sanitize_string(value: str | None, max_length: int = 255) -> str | None:
    """Sanitize a string value by stripping whitespace and truncating.

    Args:
        value: The string to sanitize.
        max_length: Maximum allowed length.

    Returns:
        Sanitized string or None if input was None.
    """
    if value is None:
        return None
    cleaned = value.strip()
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length]
    return cleaned if cleaned else None


def normalize_email(email: str | None) -> str | None:
    """Normalize an email address (lowercase, strip whitespace).

    Args:
        email: The email address to normalize.

    Returns:
        Normalized email or None if input was None/empty.
    """
    cleaned = sanitize_string(email)
    if cleaned is None:
        return None
    return cleaned.lower()


def money_to_decimal(value: float | str | Decimal | None) -> Decimal | None:
    """Safely convert a monetary value to Decimal.

    Never use float for money. This helper ensures proper conversion.

    Args:
        value: The monetary value to convert.

    Returns:
        Decimal representation or None.

    Raises:
        ValueError: If the value cannot be converted.
    """
    if value is None:
        return None
    if isinstance(value, Decimal):
        return value
    if isinstance(value, float):
        # Convert via str to avoid float precision issues
        return Decimal(str(value))
    if isinstance(value, str):
        return Decimal(value)
    raise ValueError(f"Cannot convert {type(value)} to Decimal")


def mask_sensitive(value: str | None, visible_chars: int = 4) -> str | None:
    """Mask a sensitive string, showing only the last N characters.

    Args:
        value: The sensitive string to mask.
        visible_chars: Number of characters to show at the end.

    Returns:
        Masked string or None.
    """
    if value is None:
        return None
    if len(value) <= visible_chars:
        return "*" * len(value)
    return "*" * (len(value) - visible_chars) + value[-visible_chars:]


def deep_update(base: dict[str, Any], update: dict[str, Any]) -> dict[str, Any]:
    """Recursively update a nested dictionary.

    Args:
        base: The base dictionary to update.
        update: The dictionary with updates.

    Returns:
        The updated dictionary.
    """
    for key, value in update.items():
        if isinstance(value, dict) and key in base and isinstance(base[key], dict):
            base[key] = deep_update(base[key], value)
        else:
            base[key] = value
    return base