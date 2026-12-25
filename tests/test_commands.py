import pytest

from pyredis.commands import CommandError, CommandExecutor
from pyredis.database import Database
from pyredis.persistence import AOF


def make_executor(tmp_path):
    db = Database()
    aof = AOF(tmp_path / "test.aof", fsync=False)
    return db, aof, CommandExecutor(db, aof)


def test_basic_commands_and_values_with_spaces(tmp_path):
    db, aof, executor = make_executor(tmp_path)
    assert executor.execute('SET greeting "hello world"') == "OK"
    assert executor.execute("GET greeting") == "hello world"
    assert executor.execute("EXISTS greeting") == 1
    assert executor.execute("DELETE greeting") == 1
    assert executor.execute("GET greeting") is None


def test_ttl_commands(tmp_path):
    db, aof, executor = make_executor(tmp_path)
    executor.execute("SET session active")
    assert executor.execute("EXPIRE session 60") == 1
    assert 0 <= executor.execute("TTL session") <= 60


def test_invalid_commands_are_rejected(tmp_path):
    _, _, executor = make_executor(tmp_path)
    with pytest.raises(CommandError):
        executor.execute("SET only_one_argument")
    with pytest.raises(CommandError):
        executor.execute("NOT_A_COMMAND")


def test_aof_failure_does_not_mutate_database(tmp_path):
    db = Database()
    # A directory is deliberately used as the AOF filename to force an OS error.
    bad_path = tmp_path / "aof-directory"
    bad_path.mkdir()
    executor = CommandExecutor(db, AOF(bad_path, fsync=False))
    with pytest.raises(IsADirectoryError):
        executor.execute("SET name Alex")
    assert db.get("name") is None


def test_failed_delete_persistence_keeps_key(tmp_path):
    db = Database()
    db.set("name", "Alex")
    bad_path = tmp_path / "aof-directory"
    bad_path.mkdir()
    executor = CommandExecutor(db, AOF(bad_path, fsync=False))
    with pytest.raises(IsADirectoryError):
        executor.execute("DELETE name")
    assert db.get("name") == "Alex"
