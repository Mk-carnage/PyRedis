import time

from pyredis.database import Database


def test_set_get_and_overwrite():
    db = Database()
    db.set("name", "Alex")
    assert db.get("name") == "Alex"
    db.set("name", "Sam")
    assert db.get("name") == "Sam"


def test_delete_and_exists():
    db = Database()
    db.set("x", "1")
    assert db.exists("x")
    assert db.delete("x")
    assert not db.exists("x")
    assert not db.delete("x")


def test_keys_are_sorted_and_expired_keys_are_removed():
    db = Database()
    db.set("z", "1")
    db.set("a", "2")
    db.expire_at("z", time.time() - 1)
    assert db.keys() == ["a"]


def test_ttl_semantics():
    db = Database()
    assert db.ttl("missing") == -2
    db.set("permanent", "yes")
    assert db.ttl("permanent") == -1
    db.expire("permanent", 60)
    assert 0 <= db.ttl("permanent") <= 60


def test_set_clears_expiry():
    db = Database()
    db.set("k", "old")
    db.expire("k", 60)
    db.set("k", "new")
    assert db.ttl("k") == -1


def test_expired_key_is_removed_on_access():
    db = Database()
    db.set("k", "v")
    db.expire_at("k", time.time() - 1)
    assert db.get("k") is None
    assert not db.exists("k")
