import unittest

from turanoto.booster.checker import booster_notification
from turanoto.character.rules import check_name_rules
from turanoto.character.turkish_characters import has_turkish_characters
from turanoto.config import CharacterRuleConfig


class CharacterTests(unittest.TestCase):
    def test_requested_turkish_characters_are_detected(self):
        for character in "çğıİöşü":
            with self.subTest(character=character):
                self.assertTrue(has_turkish_characters(f"Name{character}"))

    def test_ascii_name_has_no_turkish_character(self):
        self.assertFalse(has_turkish_characters("John Smith"))

    def test_booster_status_is_informational(self):
        self.assertEqual(booster_notification(True), "Booster, kontrol et.")
        self.assertIsNone(booster_notification(False))
        self.assertIn("kontrol edilemedi", booster_notification(None))

    def test_existing_name_rules_are_informational(self):
        issues = check_name_rules("Admin 123", CharacterRuleConfig())
        self.assertTrue(any("rakam" in issue.lower() for issue in issues))
        self.assertTrue(any("yasakli kelime" in issue.lower() for issue in issues))


if __name__ == "__main__":
    unittest.main()
