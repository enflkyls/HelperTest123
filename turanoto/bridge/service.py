import logging
from typing import Any, Callable, Dict, List, Optional

from ..booster.checker import booster_notification
from ..character.famous_person import research_person
from ..character.rules import check_name_rules
from ..character.turkish_characters import has_turkish_characters
from ..config import AppConfig, FamousPersonConfig
from ..core.storage import StateStore
from ..manual.notifications import actions_for_notifications
from ..ticket.manager import TicketManager


class BridgeService:
    def __init__(
        self,
        config: AppConfig,
        state: StateStore,
        logger: logging.Logger,
        on_activity: Optional[Callable[[str], None]] = None,
        famous_researcher: Optional[
            Callable[[str, FamousPersonConfig, logging.Logger], Dict[str, Any]]
        ] = None,
    ):
        self.config = config
        self.logger = logger
        self.on_activity = on_activity
        self.famous_researcher = famous_researcher or research_person
        self.ticket_manager = TicketManager(config, state, logger)
        self.enabled = True

    def public_config(self) -> Dict[str, Any]:
        cfg = self.config
        return {
            "guild_id": cfg.guild_id,
            "ticket_category_id": cfg.ticket_category_id,
            "required_role_id": cfg.required_role_id,
            "booster_role_id": cfg.booster_role_id,
            "notification_channel_id": cfg.notification_channel_id,
            "character_channel_id": cfg.character_channel_id,
            "excluded_user_ids": list(cfg.buyrun.excluded_user_ids),
            "features": vars(cfg.features),
            "buyrun_enabled": cfg.buyrun.enabled,
        }

    def handle_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        if not self.enabled:
            return {"actions": []}
        if event["type"] == "ticket_open":
            action = self.ticket_manager.handle_open(event)
            if self.on_activity:
                self.on_activity("Yeni destek bileti incelendi.")
            return {"actions": [action] if action else []}

        if event["guild_id"] != self.config.guild_id:
            return {"actions": []}
        if (
            not self.config.character_channel_id
            or event["channel_id"] != self.config.character_channel_id
        ):
            return {"actions": []}

        if self.on_activity:
            self.on_activity("Karakter başvuru mesajı incelendi.")
        messages: List[str] = []
        if self.config.features.character_rule_check:
            reasons = check_name_rules(event["name"], self.config.character_rules)
            if reasons:
                messages.append("Manuel kontrol gerekli: " + " ".join(reasons))
        if self.config.features.turkish_character_check and has_turkish_characters(event["name"]):
            self.logger.info("Başvuru adında Türkçe harf bulundu.")
            messages.append("Türkçe karakter var, kontrol et.")

        if self.config.features.booster_check:
            message = booster_notification(event["is_boosting"])
            if message:
                self.logger.info(
                    "Kullanıcı sunucuyu takviye ediyor."
                    if event["is_boosting"]
                    else "Sunucu takviyesi bilgisi alınamadı."
                )
                messages.append(message)

        if self.config.features.famous_person_check:
            result = self.famous_researcher(
                event["name"], self.config.famous_person, self.logger
            )
            status = result["status"]
            if status == "verified" and result["followers"] > self.config.famous_person.follower_threshold:
                self.logger.info("Kesin kişi eşleşmesinin takipçi sayısı eşiği aşıyor.")
                messages.append(
                    "Karakter adı ünlü bir kişiyle eşleşiyor. "
                    f"Instagram Graph API hesabı: @{result['account']} "
                    f"({result['followers']:,} takipçi). Manuel kontrol gerekli."
                )
            elif status in ("ambiguous", "unavailable"):
                self.logger.warning("Ünlü kişi araştırması doğrulanamadı.")
                messages.append(
                    "Ünlü kişi/takipçi kontrol edilemedi; manuel kontrol gerekli."
                )

        if messages and not self.config.notification_channel_id:
            self.logger.warning("Karakter bildirimi atlandı; bildirim kanalı ayarlanmamış.")
        return {
            "actions": actions_for_notifications(self.config.notification_channel_id, messages)
        }

    def acknowledge(self, action_id: str, success: bool) -> bool:
        return self.ticket_manager.acknowledge(action_id, success)
