# -*- coding: utf-8 -*-
"""
test_cachedb.py —— CacheDB 基础缓存的 pytest 测试（任务一）

仅覆盖基础缓存操作：set / get / delete / exists / keys / clear / 类型校验。
"""

import pytest

from cacheDB import CacheDB


@pytest.fixture
def db():
    """每个测试拿到一个干净的空缓存实例。"""
    return CacheDB()


class TestBasicCache:
    def test_set_and_get(self, db):
        db.set("name", "alice")
        assert db.get("name") == "alice"

    def test_update_existing_key(self, db):
        db.set("count", "1")
        db.set("count", "2")
        assert db.get("count") == "2"

    def test_get_missing_key_returns_none(self, db):
        assert db.get("no_such_key") is None

    def test_delete_existing_key(self, db):
        db.set("k", "v")
        assert db.delete("k") is True
        assert db.get("k") is None

    def test_delete_missing_key_returns_false(self, db):
        assert db.delete("no_such_key") is False

    def test_exists(self, db):
        assert db.exists("a") is False
        db.set("a", "1")
        assert db.exists("a") is True

    def test_keys_returns_all(self, db):
        db.set("x", "1")
        db.set("y", "2")
        assert sorted(db.keys()) == ["x", "y"]

    def test_clear(self, db):
        db.set("x", "1")
        db.set("y", "2")
        assert db.clear() is True
        assert db.keys() == []

    def test_non_string_value_raises(self, db):
        with pytest.raises(TypeError):
            db.set("num", 123)  # type: ignore[arg-type]
