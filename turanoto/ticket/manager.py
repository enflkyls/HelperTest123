import logging
import threading
import time
import uuid
from typing import Any, Dict, Optional

from ..config import AppConfig
from ..core.storage import StateStore
from ..core.validators import channel_created_at_ms


class TicketManager:
    def __init__(self, config: AppConfig, state: StateStore, logger: logging.Logger):
        self.config = config
        self.state = state
        self.logger = logger
        self._last_action_at = None
        self._lock = threading.Lock()

    def handle_open(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        cfg = self.config
        channel_id = event["channel_id"]
        created_at_ms = channel_created_at_ms(channel_id)

        if event["guild_id"] != cfg.guild_id or event["category_id"] != cfg.ticket_category_id:
            return None

        if created_at_ms <= self.state.session_started_at_ms:
            self.logger.info("Existing ticket ignored at startup.")
            return None
        if self.state.ticket_status(channel_id) is not None:
            self.logger.info("Previously processed ticket ignored.")
            return None

        if not cfg.features.ticket_automation or not cfg.features.buyrun_message or not cfg.buyrun.enabled:
            self.logger.info("New ticket detected; automated buyrun is disabled.")
            return None
        if not cfg.required_role_id:
            self.logger.warning("Buyrun skipped because no required role is configured.")
            return None
        if not event["history_complete"] or event["staff_replied"] is None:
            self.logger.warning("Buyrun skipped because ticket history could not be verified.")
            return None
        if event["staff_replied"]:
            self.logger.info("Buyrun skipped because a required-role member already replied.")
            return None
        requester_id = event["requester_id"]
        if not requester_id:
            self.logger.warning("Buyrun skipped because the ticket requester is unknown.")
            return None
        if requester_id in cfg.buyrun.excluded_user_ids:
            self.logger.info("Buyrun skipped for an excluded requester.")
            return None
        action_id = uuid.uuid4().hex
        with self._lock:
            now = time.monotonic()
            if (
                self._last_action_at is not None
                and now - self._last_action_at < cfg.buyrun.cooldown_seconds
            ):
                self.logger.warning("Buyrun skipped by the configured cooldown.")
                return None
            if not self.state.reserve_ticket(channel_id, created_at_ms, action_id):
                self.logger.info("Duplicate ticket event ignored.")
                return None
            self._last_action_at = now
        self.logger.info("New ticket qualified; buyrun action queued.")
        return {
            "action_id": action_id,
            "type": "send_message",
            "channel_id": channel_id,
            "content": cfg.buyrun.message,
        }

    def acknowledge(self, action_id: str, success: bool) -> bool:
        updated = self.state.acknowledge_action(action_id, success)
        if updated:
            self.logger.info("Buyrun message sent." if success else "Buyrun message failed.")
        return updated
