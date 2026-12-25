import json
import socket
import threading
import time

from pyredis.commands import CommandExecutor
from pyredis.database import Database
from pyredis.persistence import AOF
from pyredis.server import create_server


def test_tcp_server_handles_commands(tmp_path):
    db = Database()
    executor = CommandExecutor(db, AOF(tmp_path / "server.aof", fsync=False))
    server = create_server(executor, host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with socket.create_connection(server.server_address, timeout=2) as sock:
            reader = sock.makefile("r", encoding="utf-8")
            writer = sock.makefile("w", encoding="utf-8")
            writer.write("SET name Alex\n")
            writer.flush()
            assert json.loads(reader.readline()) == {"ok": True, "result": "OK"}
            writer.write("GET name\n")
            writer.flush()
            assert json.loads(reader.readline()) == {"ok": True, "result": "Alex"}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
