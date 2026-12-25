import time

from pyredis.database import Database
from pyredis.persistence import AOF


def test_append_and_replay(tmp_path):
    path = tmp_path / "appendonly.aof"
    aof = AOF(path, fsync=False)
    aof.append("SET name Alex")
    aof.append("SET city Chennai")
    db = Database()
    stats = aof.replay(db)
    assert db.get("name") == "Alex"
    assert db.get("city") == "Chennai"
    assert stats == {
        "records_read": 2,
        "records_applied": 2,
        "records_skipped": 0,
    }


def test_replay_preserves_command_order(tmp_path):
    path = tmp_path / "appendonly.aof"
    path.write_text("SET name Alex\nDELETE name\nSET name Sam\n")
    db = Database()
    AOF(path, fsync=False).replay(db)
    assert db.get("name") == "Sam"


def test_replay_expiry_uses_absolute_timestamp(tmp_path):
    path = tmp_path / "appendonly.aof"
    path.write_text(f"SET session active\nEXPIREAT session {time.time() - 1}\n")
    db = Database()
    AOF(path, fsync=False).replay(db)
    assert db.get("session") is None


def test_replay_skips_corrupted_and_incomplete_records(tmp_path):
    path = tmp_path / "appendonly.aof"
    path.write_text("SET good value\nUNKNOWN x\nSET broken\nSET final value")
    db = Database()
    stats = AOF(path, fsync=False).replay(db)
    assert db.get("good") == "value"
    assert db.get("final") is None
    assert stats["records_applied"] == 1
    assert stats["records_skipped"] == 3


def test_missing_file_is_empty_recovery(tmp_path):
    db = Database()
    stats = AOF(tmp_path / "missing.aof", fsync=False).replay(db)
    assert stats["records_read"] == 0


def test_append_rejects_empty_and_multiline_commands(tmp_path):
    aof = AOF(tmp_path / "test.aof", fsync=False)
    import pytest
    with pytest.raises(ValueError):
        aof.append("   ")
    with pytest.raises(ValueError):
        aof.append("SET a 1\nDELETE a")
    assert not (tmp_path / "test.aof").exists()
