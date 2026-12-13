import logging
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from turanoto.bridge.service import BridgeService
from turanoto.character.famous_person import research_person
from turanoto.config import AppConfig
from turanoto.core.storage import StateStore


class FamousPersonTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.logger = logging.getLogger("test.famous")
        self.config = AppConfig(
            guild_id="12345678901234567",
            notification_channel_id="22345678901234567",
            character_channel_id="32345678901234567",
        )
        self.config.features.famous_person_check = True
        self.config.famous_person.instagram_business_account_id = "123456789"
        self.config.famous_person.instagram_access_token = "test-token"
        self.config.famous_person.instagram_api_version = "v99.0"
        self.state = StateStore(Path(self.temp.name) / "state.sqlite3")

    def tearDown(self):
        self.temp.cleanup()

    def test_exact_person_over_threshold_notifies(self):
        researcher = lambda *_: {
            "status": "verified",
            "account": "known.person",
            "followers": 100001,
        }
        service = BridgeService(
            self.config, self.state, self.logger, famous_researcher=researcher
        )
        result = service.handle_event(self.event())
        self.assertIn("100,001", result["actions"][0]["content"])
        self.assertIn("Manuel kontrol gerekli", result["actions"][0]["content"])

    def test_threshold_is_strictly_greater_than_one_hundred_thousand(self):
        researcher = lambda *_: {
            "status": "verified",
            "account": "known.person",
            "followers": 100000,
        }
        service = BridgeService(
            self.config, self.state, self.logger, famous_researcher=researcher
        )
        self.assertEqual(service.handle_event(self.event())["actions"], [])

    def test_ambiguous_match_requests_manual_check(self):
        researcher = lambda *_: {"status": "ambiguous"}
        service = BridgeService(
            self.config, self.state, self.logger, famous_researcher=researcher
        )
        self.assertIn("kontrol edilemedi", service.handle_event(self.event())["actions"][0]["content"])

    def test_search_failure_is_reported_as_unavailable(self):
        with patch(
            "turanoto.character.famous_person._json_get",
            side_effect=OSError("network down"),
        ):
            result = research_person(
                "Example Person", self.config.famous_person, self.logger
            )
        self.assertEqual(result["status"], "unavailable")

    def test_character_event_is_ignored_without_configured_channel(self):
        self.config.character_channel_id = ""
        service = BridgeService(
            self.config,
            self.state,
            self.logger,
            famous_researcher=lambda *_: self.fail("unexpected research"),
        )
        self.assertEqual(service.handle_event(self.event())["actions"], [])

    def event(self):
        return {
            "type": "character_application",
            "guild_id": self.config.guild_id,
            "channel_id": "32345678901234567",
            "user_id": "42345678901234567",
            "message_id": "52345678901234567",
            "name": "Example Person",
            "is_boosting": None,
        }


if __name__ == "__main__":
    unittest.main()
