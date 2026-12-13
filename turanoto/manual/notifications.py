from typing import Dict, List


def notification_action(channel_id: str, content: str) -> Dict[str, str]:
    return {
        "type": "send_message",
        "channel_id": channel_id,
        "content": content,
    }


def actions_for_notifications(channel_id: str, messages: List[str]) -> List[Dict[str, str]]:
    if not channel_id:
        return []
    return [notification_action(channel_id, message) for message in messages]
