"""Command validation and write-ahead execution."""

import math
import shlex
import threading
import time


class CommandError(Exception):
    """Raised when a client command is invalid."""


class CommandExecutor:
    def __init__(self, database, aof):
        self.db = database
        self.aof = aof
        self._lock = threading.RLock()

    @staticmethod
    def _record(*parts):
        return shlex.join([str(part) for part in parts])

    def execute(self, line):
        try:
            parts = shlex.split(line)
        except ValueError as exc:
            raise CommandError(f"Invalid command syntax: {exc}") from exc

        if not parts:
            raise CommandError("Empty command")

        command = parts[0].upper()
        args = parts[1:]

        if command == "PING":
            self._require(args, 0)
            return "PONG"

        if command == "SET":
            self._require(args, 2)
            key, value = args
            with self._lock:
                # Write-ahead: persist successfully before changing memory.
                self.aof.append(self._record("SET", key, value))
                self.db.set(key, value)
            return "OK"

        if command == "GET":
            self._require(args, 1)
            value = self.db.get(args[0])
            return value

        if command == "DELETE":
            self._require(args, 1)
            key = args[0]
            with self._lock:
                if not self.db.exists(key):
                    return 0
                self.aof.append(self._record("DELETE", key))
                self.db.delete(key)
            return 1

        if command == "EXISTS":
            self._require(args, 1)
            return int(self.db.exists(args[0]))

        if command == "KEYS":
            self._require(args, 0)
            return self.db.keys()

        if command == "EXPIRE":
            self._require(args, 2)
            key, seconds_text = args
            try:
                seconds = float(seconds_text)
            except ValueError as exc:
                raise CommandError("EXPIRE seconds must be numeric") from exc
            if not math.isfinite(seconds):
                raise CommandError("EXPIRE seconds must be finite")
            with self._lock:
                if not self.db.exists(key):
                    return 0
                deadline = time.time() + seconds
                self.aof.append(self._record("EXPIREAT", key, deadline))
                self.db.expire_at(key, deadline)
            return 1

        if command == "EXPIREAT":
            self._require(args, 2)
            key, timestamp_text = args
            try:
                timestamp = float(timestamp_text)
            except ValueError as exc:
                raise CommandError("EXPIREAT timestamp must be numeric") from exc
            if not math.isfinite(timestamp):
                raise CommandError("EXPIREAT timestamp must be finite")
            with self._lock:
                if not self.db.exists(key):
                    return 0
                self.aof.append(self._record("EXPIREAT", key, timestamp))
                self.db.expire_at(key, timestamp)
            return 1

        if command == "TTL":
            self._require(args, 1)
            return self.db.ttl(args[0])

        raise CommandError(f"Unknown command: {command}")

    @staticmethod
    def _require(args, count):
        if len(args) != count:
            raise CommandError(
                f"Expected {count} argument(s), received {len(args)}"
            )
