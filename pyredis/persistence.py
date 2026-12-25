"""Append-only-file persistence and recovery."""

import math
import os
import shlex


class AOF:
    def __init__(self, filename="appendonly.aof", fsync=True):
        self.filename = os.fspath(filename)
        self.fsync = fsync

    def append(self, command):
        if not isinstance(command, str):
            raise TypeError("AOF command must be a string")
        if not command.strip():
            raise ValueError("AOF command cannot be empty")
        if "\n" in command or "\r" in command:
            raise ValueError("AOF command cannot contain newline characters")

        directory = os.path.dirname(os.path.abspath(self.filename))
        os.makedirs(directory, exist_ok=True)
        with open(self.filename, "a", encoding="utf-8") as file:
            file.write(command + "\n")
            file.flush()
            if self.fsync:
                os.fsync(file.fileno())

    def replay(self, db):
        stats = {
            "records_read": 0,
            "records_applied": 0,
            "records_skipped": 0,
        }

        try:
            with open(self.filename, "r", encoding="utf-8") as file:
                for line in file:
                    if not line.endswith("\n"):
                        stats["records_skipped"] += 1
                        continue

                    try:
                        parts = shlex.split(line.strip())
                    except ValueError:
                        stats["records_read"] += 1
                        stats["records_skipped"] += 1
                        continue

                    if not parts:
                        continue

                    stats["records_read"] += 1
                    command = parts[0].upper()

                    try:
                        if command == "SET" and len(parts) == 3:
                            db.set(parts[1], parts[2])
                        elif command == "DELETE" and len(parts) == 2:
                            db.delete(parts[1])
                        elif command == "EXPIREAT" and len(parts) == 3:
                            timestamp = float(parts[2])
                            if not math.isfinite(timestamp):
                                raise ValueError("non-finite expiry")
                            db.expire_at(parts[1], timestamp)
                        else:
                            raise ValueError("invalid AOF command")
                        stats["records_applied"] += 1
                    except (ValueError, TypeError, IndexError):
                        stats["records_skipped"] += 1
        except FileNotFoundError:
            pass

        return stats
