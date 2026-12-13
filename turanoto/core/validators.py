import re
from typing import Any


DISCORD_ID_PATTERN = re.compile(r"^[0-9]{15,22}$")
MAX_MESSAGE_LENGTH = 2000


class ValidationError(ValueError):
    """Raised when a configuration value or bridge event is invalid."""


def is_discord_id(value: Any, *, allow_empty: bool = False) -> bool:
    if allow_empty and value == "":
        return True
    return isinstance(value, str) and DISCORD_ID_PATTERN.fullmatch(value) is not None


def require_discord_id(value: Any, field: str, *, allow_empty: bool = False) -> str:
    if not is_discord_id(value, allow_empty=allow_empty):
        raise ValidationError(f"{field} geçerli bir Discord ID'si olmalıdır.")
    return value


def validate_text(value: Any, field: str, *, maximum: int = MAX_MESSAGE_LENGTH) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"{field} metin olmalıdır.")
    value = value.strip()
    if not value or len(value) > maximum:
        raise ValidationError(f"{field} 1-{maximum} karakter olmalıdır.")
    return value


def channel_created_at_ms(channel_id: str) -> int:
    require_discord_id(channel_id, "channel_id")
    return (int(channel_id) >> 22) + 1_420_070_400_000
