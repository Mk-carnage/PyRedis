"""Threaded TCP server for PyRedis."""

import json
import socketserver

from .commands import CommandError


class _Handler(socketserver.StreamRequestHandler):
    def handle(self):
        for raw_line in self.rfile:
            if len(raw_line) > 65536:
                self._send({"ok": False, "error": "Command too large"})
                continue
            try:
                command = raw_line.decode("utf-8").rstrip("\r\n")
                result = self.server.executor.execute(command)
                response = {"ok": True, "result": result}
            except (UnicodeDecodeError, CommandError) as exc:
                response = {"ok": False, "error": str(exc)}
            except OSError as exc:
                response = {"ok": False, "error": f"Persistence error: {exc}"}
            except Exception:
                response = {"ok": False, "error": "Internal server error"}
            self._send(response)

    def _send(self, response):
        payload = json.dumps(response, ensure_ascii=False) + "\n"
        self.wfile.write(payload.encode("utf-8"))
        self.wfile.flush()


class PyRedisTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, address, executor):
        self.executor = executor
        super().__init__(address, _Handler)


def create_server(executor, host="127.0.0.1", port=5000):
    return PyRedisTCPServer((host, port), executor)
