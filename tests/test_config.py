import unittest
import json
import tempfile
from pathlib import Path

from turanoto.config import AppConfig, ConfigStore
from turanoto.core.validators import ValidationError


class ConfigTests(unittest.TestCase):
    def test_feature_defaults_are_disabled(self):
        config = AppConfig()
        self.assertFalse(config.features.ticket_automation)
        self.assertFalse(config.buyrun.enabled)

    def test_non_loopback_bridge_is_rejected(self):
        with self.assertRaises(ValidationError):
            AppConfig.from_dict({"bridge_host": "0.0.0.0"})

    def test_invalid_discord_id_is_rejected(self):
        with self.assertRaises(ValidationError):
            AppConfig.from_dict({"guild_id": "not-an-id"})

    def test_legacy_settings_migrate_without_enabling_automation(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.json"
            legacy_path = Path(directory) / "settings.json"
            legacy_path.write_text(
                json.dumps({"reply_text": "Custom greeting", "bridge_port": 9000}),
                encoding="utf-8",
            )
            config = ConfigStore(config_path).load()
            self.assertEqual(config.buyrun.message, "Custom greeting")
            self.assertEqual(config.bridge_port, 9000)
            self.assertFalse(config.features.ticket_automation)
            self.assertFalse(config.buyrun.enabled)

    def test_invalid_legacy_settings_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.json"
            legacy_path = Path(directory) / "settings.json"
            legacy_path.write_text("{", encoding="utf-8")
            with self.assertRaises(ValidationError):
                ConfigStore(config_path).load()


if __name__ == "__main__":
    unittest.main()
