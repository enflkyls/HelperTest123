import re
from typing import Any, Dict

from ..core.validators import (
    ValidationError,
    require_discord_id,
    validate_text,
)


def validate_event(payload: Any) -> Dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError("event must be a JSON object")
    event_type = payload.get("type")
    if event_type == "ticket_open":
        guild_id = require_discord_id(payload.get("guild_id"), "guild_id")
        channel_id = require_discord_id(payload.get("channel_id"), "channel_id")
        category_id = require_discord_id(payload.get("category_id"), "category_id")
        requester_id = payload.get("requester_id")
        if requester_id is not None:
            requester_id = require_discord_id(requester_id, "requester_id")
        staff_replied = payload.get("staff_replied")
        if staff_replied is not None and not isinstance(staff_replied, bool):
            raise ValidationError("staff_replied must be boolean or null")
        history_complete = payload.get("history_complete")
        if not isinstance(history_complete, bool):
            raise ValidationError("history_complete must be boolean")
        return {
            "type": event_type,
            "guild_id": guild_id,
            "channel_id": channel_id,
            "category_id": category_id,
            "requester_id": requester_id,
            "staff_replied": staff_replied,
            "history_complete": history_complete,
        }

    if event_type == "character_application":
        guild_id = require_discord_id(payload.get("guild_id"), "guild_id")
        channel_id = require_discord_id(payload.get("channel_id"), "channel_id")
        user_id = require_discord_id(payload.get("user_id"), "user_id")
        message_id = require_discord_id(payload.get("message_id"), "message_id")
        name = validate_text(payload.get("name"), "name", maximum=60)
        age = payload.get("age")
        if age is not None and (
            isinstance(age, bool) or not isinstance(age, int) or not 1 <= age <= 130
        ):
            raise ValidationError("age must be an integer from 1 to 130 or null")
        booster = payload.get("is_boosting")
        if booster is not None and not isinstance(booster, bool):
            raise ValidationError("is_boosting must be boolean or null")
        return {
            "type": event_type,
            "guild_id": guild_id,
            "channel_id": channel_id,
            "user_id": user_id,
            "message_id": message_id,
            "name": name,
            "age": age,
            "is_boosting": booster,
        }

    raise ValidationError("unsupported event type")


def validate_ack(payload: Any) -> Dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError("acknowledgement must be a JSON object")
    action_id = payload.get("action_id")
    if not isinstance(action_id, str) or not re.fullmatch(r"[a-f0-9]{32}", action_id):
        raise ValidationError("action_id is invalid")
    success = payload.get("success")
    if not isinstance(success, bool):
        raise ValidationError("success must be boolean")
    error = payload.get("error", "")
    if not isinstance(error, str) or len(error) > 160:
        raise ValidationError("error must be at most 160 characters")
    return {"action_id": action_id, "success": success}
