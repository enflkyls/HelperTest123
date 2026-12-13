import logging
import tempfile
import unittest
from pathlib import Path

from turanoto.booster.checker import booster_notification
from turanoto.bridge.service import BridgeService
from turanoto.character.rules import check_name_rules
from turanoto.character.turkish_characters import has_turkish_characters
from turanoto.config import AppConfig, CharacterRuleConfig
from turanoto.core.storage import StateStore


class CharacterTests(unittest.TestCase):
    def test_requested_turkish_characters_are_detected(self):
        for character in "çğıİöşüÇĞIİÖŞÜ":
            with self.subTest(character=character):
                self.assertTrue(has_turkish_characters(f"Name{character}"))

    def test_ascii_name_has_no_turkish_character(self):
        self.assertFalse(has_turkish_characters("John Smith"))

    def test_booster_status_is_informational(self):
        self.assertEqual(
            booster_notification(True),
            "Kullanıcı sunucuyu takviye ediyor, kontrol et.",
        )
        self.assertIsNone(booster_notification(False))
        self.assertIn("kontrol edilemedi", booster_notification(None))

    def test_existing_name_rules_are_informational(self):
        issues = check_name_rules("Admin 123", CharacterRuleConfig())
        self.assertTrue(any("rakam" in issue.lower() for issue in issues))
        self.assertTrue(any("yasaklı kelime" in issue.lower() for issue in issues))

    def test_character_name_and_turkish_alerts_go_to_notification_channel(self):
        with tempfile.TemporaryDirectory() as directory:
            config = AppConfig(
                guild_id="12345678901234567",
                notification_channel_id="22345678901234567",
                character_channel_id="32345678901234567",
            )
            config.features.character_rule_check = True
            config.features.turkish_character_check = True
            service = BridgeService(
                config,
                StateStore(Path(directory) / "state.sqlite3"),
                logging.getLogger("test.character.service"),
            )
            result = service.handle_event({
                "type": "character_application",
                "guild_id": config.guild_id,
                "channel_id": config.character_channel_id,
                "user_id": "42345678901234567",
                "message_id": "52345678901234567",
                "name": "Şirin",
                "age": None,
                "is_boosting": None,
            })
            self.assertTrue(result["actions"])
            content = "\n".join(action["content"] for action in result["actions"])
            self.assertTrue(
                all(action["channel_id"] == config.notification_channel_id
                    for action in result["actions"])
            )
            self.assertIn("İsim ve soyisim", content)
            self.assertIn("Türkçe karakter var", content)


if __name__ == "__main__":
    unittest.main()
