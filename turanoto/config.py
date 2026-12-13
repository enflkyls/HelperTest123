import json
import os
import secrets
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from .core.validators import (
    MAX_MESSAGE_LENGTH,
    ValidationError,
    is_discord_id,
)


def default_config_path() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(os.environ.get("TURAN_CONFIG", Path(base) / "TuranOtoYardim" / "config.json"))


@dataclass
class Features:
    ticket_automation: bool = False
    buyrun_message: bool = False
    character_rule_check: bool = False
    turkish_character_check: bool = False
    famous_person_check: bool = False
    booster_check: bool = False


@dataclass
class BuyrunConfig:
    enabled: bool = False
    message: str = "Merhaba, buyurun. Size nasıl yardımcı olabiliriz?"
    cooldown_seconds: float = 3.0
    excluded_user_ids: List[str] = field(default_factory=list)


@dataclass
class FamousPersonConfig:
    follower_threshold: int = 100_000
    instagram_business_account_id: str = ""
    instagram_access_token: str = ""
    instagram_api_version: str = ""
    request_timeout_seconds: float = 4.0


@dataclass
class CharacterRuleConfig:
    require_two_name_parts: bool = True
    disallow_digits: bool = True
    banned_words: List[str] = field(default_factory=lambda: [
        "admin", "owner", "god", "killer", "zeus", "hitler", "ninja",
        "dragon", "noob", "bot", "test",
    ])


@dataclass
class AppConfig:
    guild_id: str = ""
    ticket_category_id: str = ""
    required_role_id: str = ""
    booster_role_id: str = ""
    notification_channel_id: str = ""
    character_channel_id: str = ""
    bridge_host: str = "127.0.0.1"
    bridge_port: int = 8765
    bridge_token: str = ""
    features: Features = field(default_factory=Features)
    buyrun: BuyrunConfig = field(default_factory=BuyrunConfig)
    famous_person: FamousPersonConfig = field(default_factory=FamousPersonConfig)
    character_rules: CharacterRuleConfig = field(default_factory=CharacterRuleConfig)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AppConfig":
        if not isinstance(data, dict):
            raise ValidationError("The config root must be a JSON object")
        allowed = {
            "guild_id", "ticket_category_id", "required_role_id", "booster_role_id",
            "notification_channel_id", "character_channel_id", "bridge_host",
            "bridge_port", "bridge_token", "features", "buyrun", "famous_person",
            "character_rules",
        }
        unknown = set(data) - allowed
        if unknown:
            raise ValidationError("Unknown configuration keys: " + ", ".join(sorted(unknown)))

        config = cls()
        for key in (
            "guild_id", "ticket_category_id", "required_role_id", "booster_role_id",
            "notification_channel_id", "character_channel_id",
        ):
            value = data.get(key, getattr(config, key))
            if not is_discord_id(value, allow_empty=True):
                raise ValidationError(f"{key} must be an empty string or Discord ID")
            setattr(config, key, value)

        host = data.get("bridge_host", config.bridge_host)
        if host != "127.0.0.1":
            raise ValidationError("bridge_host must be 127.0.0.1")
        config.bridge_host = host

        port = data.get("bridge_port", config.bridge_port)
        if isinstance(port, bool) or not isinstance(port, int) or not 1024 <= port <= 65535:
            raise ValidationError("bridge_port must be an integer from 1024 to 65535")
        config.bridge_port = port

        token = data.get("bridge_token", config.bridge_token)
        if not isinstance(token, str) or (token and not 32 <= len(token) <= 256):
            raise ValidationError("bridge_token must be empty or 32-256 characters")
        config.bridge_token = token

        feature_data = data.get("features", {})
        if not isinstance(feature_data, dict):
            raise ValidationError("features must be an object")
        for key in config.features.__dataclass_fields__:
            value = feature_data.get(key, getattr(config.features, key))
            if not isinstance(value, bool):
                raise ValidationError(f"features.{key} must be boolean")
            setattr(config.features, key, value)
        if set(feature_data) - set(config.features.__dataclass_fields__):
            raise ValidationError("features contains an unknown option")

        buyrun_data = data.get("buyrun", {})
        if not isinstance(buyrun_data, dict):
            raise ValidationError("buyrun must be an object")
        if set(buyrun_data) - set(config.buyrun.__dataclass_fields__):
            raise ValidationError("buyrun contains an unknown option")
        enabled = buyrun_data.get("enabled", config.buyrun.enabled)
        message = buyrun_data.get("message", config.buyrun.message)
        cooldown = buyrun_data.get("cooldown_seconds", config.buyrun.cooldown_seconds)
        excluded = buyrun_data.get("excluded_user_ids", config.buyrun.excluded_user_ids)
        if not isinstance(enabled, bool):
            raise ValidationError("buyrun.enabled must be boolean")
        if not isinstance(message, str) or not 1 <= len(message) <= MAX_MESSAGE_LENGTH:
            raise ValidationError(f"buyrun.message must contain 1-{MAX_MESSAGE_LENGTH} characters")
        if isinstance(cooldown, bool) or not isinstance(cooldown, (int, float)) or not 0 <= cooldown <= 300:
            raise ValidationError("buyrun.cooldown_seconds must be from 0 to 300")
        if not isinstance(excluded, list) or any(not is_discord_id(item) for item in excluded):
            raise ValidationError("buyrun.excluded_user_ids must contain Discord IDs")
        config.buyrun = BuyrunConfig(enabled, message, float(cooldown), list(dict.fromkeys(excluded)))

        famous_data = data.get("famous_person", {})
        if not isinstance(famous_data, dict):
            raise ValidationError("famous_person must be an object")
        if set(famous_data) - set(config.famous_person.__dataclass_fields__):
            raise ValidationError("famous_person contains an unknown option")
        threshold = famous_data.get("follower_threshold", config.famous_person.follower_threshold)
        business_id = famous_data.get(
            "instagram_business_account_id",
            config.famous_person.instagram_business_account_id,
        )
        access_token = famous_data.get(
            "instagram_access_token", config.famous_person.instagram_access_token
        )
        api_version = famous_data.get("instagram_api_version", "")
        timeout = famous_data.get(
            "request_timeout_seconds", config.famous_person.request_timeout_seconds
        )
        if isinstance(threshold, bool) or not isinstance(threshold, int) or not 1 <= threshold <= 1_000_000_000:
            raise ValidationError("famous_person.follower_threshold is out of range")
        if not isinstance(business_id, str) or (business_id and not business_id.isdigit()):
            raise ValidationError("instagram_business_account_id must be numeric")
        if not isinstance(access_token, str):
            raise ValidationError("instagram_access_token must be text")
        if not isinstance(api_version, str) or (api_version and not api_version.startswith("v")):
            raise ValidationError("instagram_api_version must be empty or start with v")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 1 <= timeout <= 10:
            raise ValidationError("request_timeout_seconds must be from 1 to 10")
        config.famous_person = FamousPersonConfig(
            threshold, business_id, access_token, api_version, float(timeout)
        )

        rules_data = data.get("character_rules", {})
        if not isinstance(rules_data, dict):
            raise ValidationError("character_rules must be an object")
        if set(rules_data) - set(config.character_rules.__dataclass_fields__):
            raise ValidationError("character_rules contains an unknown option")
        require_two_parts = rules_data.get(
            "require_two_name_parts", config.character_rules.require_two_name_parts
        )
        disallow_digits = rules_data.get(
            "disallow_digits", config.character_rules.disallow_digits
        )
        banned_words = rules_data.get("banned_words", config.character_rules.banned_words)
        if not isinstance(require_two_parts, bool) or not isinstance(disallow_digits, bool):
            raise ValidationError("character_rules switches must be boolean")
        if (
            not isinstance(banned_words, list)
            or len(banned_words) > 200
            or any(not isinstance(word, str) or not word.strip() or len(word) > 40 for word in banned_words)
        ):
            raise ValidationError("character_rules.banned_words must be a list of short words")
        config.character_rules = CharacterRuleConfig(
            require_two_parts,
            disallow_digits,
            [word.strip() for word in banned_words],
        )
        return config

    def to_dict(self) -> Dict[str, Any]:
        return {
            "guild_id": self.guild_id,
            "ticket_category_id": self.ticket_category_id,
            "required_role_id": self.required_role_id,
            "booster_role_id": self.booster_role_id,
            "notification_channel_id": self.notification_channel_id,
            "character_channel_id": self.character_channel_id,
            "bridge_host": self.bridge_host,
            "bridge_port": self.bridge_port,
            "bridge_token": self.bridge_token,
            "features": vars(self.features),
            "buyrun": vars(self.buyrun),
            "famous_person": vars(self.famous_person),
            "character_rules": vars(self.character_rules),
        }


class ConfigStore:
    def __init__(self, path: Optional[Path] = None):
        self.path = Path(path or default_config_path())

    def load(self) -> AppConfig:
        try:
            with self.path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except FileNotFoundError:
            config = self._migrate_legacy_settings()
            config.bridge_token = secrets.token_urlsafe(32)
            self.save(config)
            return config
        except (OSError, json.JSONDecodeError) as exc:
            raise ValidationError(f"Cannot read configuration: {exc}") from exc

        config = AppConfig.from_dict(data)
        environment_token = os.environ.get("TURAN_BRIDGE_TOKEN")
        if environment_token:
            if not 32 <= len(environment_token) <= 256:
                raise ValidationError("TURAN_BRIDGE_TOKEN must contain 32-256 characters")
            config.bridge_token = environment_token
        elif not config.bridge_token:
            config.bridge_token = secrets.token_urlsafe(32)
            self.save(config)
        return config

    def _migrate_legacy_settings(self) -> AppConfig:
        config = AppConfig()
        legacy_path = self.path.with_name("settings.json")
        try:
            with legacy_path.open("r", encoding="utf-8") as file:
                legacy = json.load(file)
        except FileNotFoundError:
            return config
        except (OSError, json.JSONDecodeError) as exc:
            raise ValidationError(f"Cannot read legacy settings: {exc}") from exc
        if not isinstance(legacy, dict):
            raise ValidationError("Legacy settings root must be a JSON object")

        if "reply_text" in legacy:
            old_message = legacy["reply_text"]
            if not isinstance(old_message, str) or not 1 <= len(old_message) <= MAX_MESSAGE_LENGTH:
                raise ValidationError("Legacy reply_text must contain 1-2000 characters")
            config.buyrun.message = old_message
        if "bridge_port" in legacy:
            old_port = legacy["bridge_port"]
            if isinstance(old_port, bool) or not isinstance(old_port, int) or not 1024 <= old_port <= 65535:
                raise ValidationError("Legacy bridge_port must be an integer from 1024 to 65535")
            config.bridge_port = old_port
        if "follower_limit" in legacy:
            old_limit = legacy["follower_limit"]
            if (
                isinstance(old_limit, bool)
                or not isinstance(old_limit, (int, float))
                or not 1 <= old_limit <= 1_000_000_000
            ):
                raise ValidationError("Legacy follower_limit is out of range")
            config.famous_person.follower_threshold = int(old_limit)
        return config

    def save(self, config: AppConfig) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = config.to_dict()
        if os.environ.get("TURAN_BRIDGE_TOKEN"):
            data["bridge_token"] = ""
        payload = json.dumps(data, ensure_ascii=False, indent=2)
        handle, temporary = tempfile.mkstemp(
            prefix="config-", suffix=".tmp", dir=str(self.path.parent)
        )
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as file:
                file.write(payload)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, self.path)
        except OSError:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise
