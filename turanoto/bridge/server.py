import hmac
import json
import logging
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Optional
from urllib.parse import urlsplit

from ..config import AppConfig
from ..core.validators import ValidationError
from .protocol import validate_ack, validate_event
from .service import BridgeService


MAX_BODY_BYTES = 64 * 1024


class BridgeServer:
    def __init__(
        self,
        config: AppConfig,
        service: BridgeService,
        logger: logging.Logger,
    ):
        self.config = config
        self.service = service
        self.logger = logger
        self._server: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    @property
    def running(self) -> bool:
        return self._server is not None

    def start(self) -> None:
        if self.running:
            return
        if not self.config.bridge_token:
            raise ValidationError("Gizli anahtar bulunamadı; önce ayarları kaydedin.")

        bridge = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "TuranBridge/2"

            def log_message(self, _format, *_args):
                del _format, _args
                return

            def setup(self):
                super().setup()
                self.connection.settimeout(5)

            def _respond(self, status: int, data):
                encoded = json.dumps(data, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(encoded)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                try:
                    self.wfile.write(encoded)
                except (
                    BrokenPipeError,
                    ConnectionResetError,
                    ConnectionAbortedError,
                    socket.timeout,
                ):
                    bridge.logger.warning("Yerel bağlantı yanıt gönderilmeden kesildi.")

            def _authorized(self) -> bool:
                provided = self.headers.get("X-Turan-Token", "")
                return hmac.compare_digest(provided, bridge.config.bridge_token)

            def _read_json(self):
                raw_length = self.headers.get("Content-Length")
                if raw_length is None or not raw_length.isdigit():
                    raise ValidationError("İçerik uzunluğu başlığı gerekli.")
                length = int(raw_length)
                if not 0 < length <= MAX_BODY_BYTES:
                    raise ValidationError("İstek gövdesinin boyutu geçersiz.")
                if self.headers.get_content_type() != "application/json":
                    raise ValidationError("İçerik türü application/json olmalıdır.")
                raw = self.rfile.read(length)
                if len(raw) != length:
                    raise ValidationError("İstek gövdesi eksik.")
                try:
                    return json.loads(raw.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise ValidationError("Bozuk JSON biçimi.") from exc

            def do_GET(self):
                if not self._authorized():
                    self._respond(401, {"error": "unauthorized"})
                    return
                path = urlsplit(self.path)
                if path.query or path.fragment:
                    self._respond(400, {"error": "invalid_path"})
                elif path.path == "/ping":
                    self._respond(200, {"ok": True, "version": "2.0.0"})
                elif path.path == "/config":
                    self._respond(200, bridge.service.public_config())
                else:
                    self._respond(404, {"error": "not_found"})

            def do_POST(self):
                if not self._authorized():
                    self._respond(401, {"error": "unauthorized"})
                    return
                path = urlsplit(self.path)
                if path.query or path.fragment:
                    self._respond(400, {"error": "invalid_path"})
                    return
                try:
                    payload = self._read_json()
                    if path.path == "/event":
                        response = bridge.service.handle_event(validate_event(payload))
                    elif path.path == "/ack":
                        ack = validate_ack(payload)
                        response = {
                            "ok": bridge.service.acknowledge(
                                ack["action_id"], ack["success"]
                            )
                        }
                    else:
                        self._respond(404, {"error": "not_found"})
                        return
                except ValidationError as exc:
                    self._respond(400, {"error": str(exc)})
                    return
                except (OSError, socket.timeout):
                    bridge.logger.warning("Yerel bağlantı isteği zaman aşımına uğradı.")
                    self._respond(408, {"error": "request_timeout"})
                    return
                except Exception as exc:
                    bridge.logger.error("Yerel bağlantı olayı başarısız (%s).", type(exc).__name__)
                    self._respond(500, {"error": "event_failed"})
                    return
                self._respond(200, response)

            def do_PUT(self):
                self._respond(405, {"error": "method_not_allowed"})

            def do_DELETE(self):
                self._respond(405, {"error": "method_not_allowed"})

        server = ThreadingHTTPServer(
            (self.config.bridge_host, self.config.bridge_port), Handler
        )
        server.daemon_threads = True
        self._server = server
        self._thread = threading.Thread(target=server.serve_forever, daemon=True)
        self._thread.start()
        self.logger.info("Kimlik doğrulamalı yerel bağlantı başlatıldı.")

    def stop(self) -> None:
        server, self._server = self._server, None
        if server is None:
            return
        server.shutdown()
        server.server_close()
        if self._thread:
            self._thread.join(timeout=2)
        self._thread = None
        self.logger.info("Yerel bağlantı durduruldu.")
