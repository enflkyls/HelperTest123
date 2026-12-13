import logging
import tempfile
import unittest
from pathlib import Path

from turanoto.config import AppConfig
from turanoto.core.storage import StateStore
from turanoto.ticket.manager import TicketManager


DISCORD_EPOCH_MS = 1_420_070_400_000
GUILD_ID = "12345678901234567"
CATEGORY_ID = "22345678901234567"
CHANNEL_BASE = 32345678901234567
REQUESTER_ID = "42345678901234567"


def snowflake_at(timestamp_ms):
    return str((timestamp_ms - DISCORD_EPOCH_MS) << 22)


class TicketManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.state = StateStore(Path(self.temp.name) / "state.sqlite3")
        self.config = AppConfig(
            guild_id=GUILD_ID,
            ticket_category_id=CATEGORY_ID,
            required_role_id="52345678901234567",
        )
        self.config.features.ticket_automation = True
        self.config.features.buyrun_message = True
        self.config.buyrun.enabled = True
        self.config.buyrun.cooldown_seconds = 0
        self.logger = logging.getLogger("test.ticket")
        self.manager = TicketManager(self.config, self.state, self.logger)

    def tearDown(self):
        self.temp.cleanup()

    def event(self, **overrides):
        data = {
            "guild_id": GUILD_ID,
            "channel_id": snowflake_at(self.state.session_started_at_ms + 5000),
            "category_id": CATEGORY_ID,
            "requester_id": REQUESTER_ID,
            "role_mentioned": True,
            "history_complete": True,
            "staff_replied": False,
        }
        data.update(overrides)
        return data

    def test_new_ticket_queues_custom_message(self):
        self.config.buyrun.message = "Özel karşılama mesajı"
        result = self.manager.handle_open(self.event())
        self.assertEqual(result["content"], "Özel karşılama mesajı")
        self.assertEqual(result["type"], "send_message")

    def test_ticket_open_before_service_start_is_ignored(self):
        old_channel = snowflake_at(self.state.session_started_at_ms - 1000)
        self.assertIsNone(self.manager.handle_open(self.event(channel_id=old_channel)))

    def test_wrong_category_and_guild_are_ignored(self):
        self.assertIsNone(self.manager.handle_open(self.event(category_id=CHANNEL_BASE)))
        self.assertIsNone(self.manager.handle_open(self.event(guild_id=CHANNEL_BASE)))

    def test_required_role_reply_prevents_buyrun(self):
        self.assertIsNone(self.manager.handle_open(self.event(staff_replied=True)))

    def test_role_must_be_mentioned_in_ticket_messages(self):
        self.assertIsNone(self.manager.handle_open(self.event(role_mentioned=False)))

    def test_incomplete_history_prevents_buyrun(self):
        self.assertIsNone(
            self.manager.handle_open(self.event(history_complete=False, staff_replied=None))
        )

    def test_excluded_requester_is_ignored(self):
        self.config.buyrun.excluded_user_ids = [REQUESTER_ID]
        self.assertIsNone(self.manager.handle_open(self.event()))

    def test_duplicate_ticket_is_not_queued_twice(self):
        event = self.event()
        self.assertIsNotNone(self.manager.handle_open(event))
        self.assertIsNone(self.manager.handle_open(event))

    def test_restart_remembers_reserved_ticket(self):
        event = self.event()
        action = self.manager.handle_open(event)
        self.assertTrue(self.manager.acknowledge(action["action_id"], True))
        restarted_state = StateStore(self.state.path)
        restarted_manager = TicketManager(self.config, restarted_state, self.logger)
        self.assertIsNone(restarted_manager.handle_open(event))


if __name__ == "__main__":
    unittest.main()
