import json
import logging
import socket
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from turanoto.bridge.server import BridgeServer
from turanoto.bridge.service import BridgeService
from turanoto.config import AppConfig
from turanoto.core.storage import StateStore


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]
        self.config = AppConfig(bridge_port=self.port, bridge_token="x" * 40)
        self.logger = logging.getLogger("test.bridge")
        state = StateStore(Path(self.temp.name) / "state.sqlite3")
        service = BridgeService(self.config, state, self.logger)
        self.server = BridgeServer(self.config, service, self.logger)
        self.server.start()
        self.base = f"http://127.0.0.1:{self.port}"

    def tearDown(self):
        self.server.stop()
        self.temp.cleanup()

    def request(self, path, token=None, body=None, raw=None):
        payload = raw if raw is not None else (
            json.dumps(body).encode("utf-8") if body is not None else None
        )
        headers = {"X-Turan-Token": token or self.config.bridge_token}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(self.base + path, data=payload, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=2) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            with error:
                return error.code, json.loads(error.read().decode("utf-8"))

    def test_authenticated_ping(self):
        status, response = self.request("/ping")
        self.assertEqual(status, 200)
        self.assertTrue(response["ok"])

    def test_wrong_token_is_rejected(self):
        status, _ = self.request("/ping", token="wrong")
        self.assertEqual(status, 401)

    def test_invalid_json_is_rejected(self):
        status, response = self.request("/event", raw=b"{invalid")
        self.assertEqual(status, 400)
        self.assertEqual(response["error"], "Bozuk JSON biçimi.")

    def test_invalid_event_shape_is_rejected(self):
        status, _ = self.request("/event", body={"type": "ticket_open"})
        self.assertEqual(status, 400)

    def test_ticket_event_requires_role_mention_status(self):
        status, _ = self.request(
            "/event",
            body={
                "type": "ticket_open",
                "guild_id": "12345678901234567",
                "channel_id": "22345678901234567",
                "category_id": "32345678901234567",
                "requester_id": "42345678901234567",
                "staff_replied": False,
                "history_complete": True,
            },
        )
        self.assertEqual(status, 400)

    def test_bridge_restarts_after_disconnect(self):
        self.server.stop()
        self.assertFalse(self.server.running)
        self.server.start()
        self.assertTrue(self.server.running)
        status, _ = self.request("/ping")
        self.assertEqual(status, 200)

    def test_client_timeout_does_not_break_bridge(self):
        def slow_event(event):
            del event
            time.sleep(0.3)
            return {"actions": []}

        self.server.service.handle_event = slow_event
        body = {
            "type": "ticket_open",
            "guild_id": "12345678901234567",
            "channel_id": "22345678901234567",
            "category_id": "32345678901234567",
            "requester_id": "42345678901234567",
            "role_mentioned": True,
            "staff_replied": False,
            "history_complete": True,
        }
        request = urllib.request.Request(
            self.base + "/event",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "X-Turan-Token": self.config.bridge_token,
                "Content-Type": "application/json",
            },
        )
        with self.assertRaises(TimeoutError):
            urllib.request.urlopen(request, timeout=0.05)
        time.sleep(0.4)
        self.assertEqual(self.request("/ping")[0], 200)


if __name__ == "__main__":
    unittest.main()
