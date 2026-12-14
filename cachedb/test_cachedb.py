# -*- coding: utf-8 -*-
"""
test_cachedb.py —— CacheDB 的 pytest 测试

覆盖范围：
    任务一（基础缓存）：set / get / delete / exists / keys / clear / 类型校验
    任务二（持久化）：save 落盘、load 恢复、定时持久化、启动自动加载、空库处理

约定：所有测试均使用 tmp_path（pytest 内置临时目录）作为数据文件目录，
      避免污染真实工作目录中的 cachedb_data.json。
"""

import json
import os
import time

import pytest

from cacheDB import CacheDB


# ---------------------------------------------------------------------- #
# 任务一：基础缓存操作
# ---------------------------------------------------------------------- #
class TestBasicCache:
    @pytest.fixture
    def db(self):
        """基础测试使用关闭持久化的干净空实例。"""
        return CacheDB(filename="unused.json", auto_save=False)

    def test_set_and_get(self, db):
        """set 后 get 应能取到对应值。"""
        assert db.set("name", "alice") is True
        assert db.get("name") == "alice"

    def test_update_existing_key(self, db):
        """键已存在时应更新值而非报错。"""
        db.set("count", "1")
        db.set("count", "2")
        assert db.get("count") == "2"

    def test_get_missing_key_returns_none(self, db):
        """键不存在时 get 返回 None。"""
        assert db.get("no_such_key") is None

    def test_delete_existing_key(self, db):
        """删除存在的键返回 True，删除后 get 为 None。"""
        db.set("k", "v")
        assert db.delete("k") is True
        assert db.get("k") is None

    def test_delete_missing_key_returns_false(self, db):
        """删除不存在的键返回 False。"""
        assert db.delete("no_such_key") is False

    def test_exists(self, db):
        """存在返回 True，不存在返回 False。"""
        assert db.exists("a") is False
        db.set("a", "1")
        assert db.exists("a") is True

    def test_keys_returns_all(self, db):
        """keys 应返回所有已设置的键。"""
        db.set("x", "1")
        db.set("y", "2")
        assert sorted(db.keys()) == ["x", "y"]

    def test_clear(self, db):
        """clear 后所有键都被清空。"""
        db.set("x", "1")
        db.set("y", "2")
        assert db.clear() is True
        assert db.keys() == []

    def test_non_string_value_raises(self, db):
        """值为非字符串类型时应抛出 TypeError。"""
        with pytest.raises(TypeError):
            db.set("num", 123)  # type: ignore[arg-type]


# ---------------------------------------------------------------------- #
# 任务二：持久化功能
# ---------------------------------------------------------------------- #
@pytest.fixture
def db_file(tmp_path):
    """每个持久化测试拿到一个独立的临时数据文件路径。"""
    return str(tmp_path / "cachedb_data.json")


class TestPersistence:
    def test_save_creates_file(self, db_file):
        """save 后数据文件应被正确创建且内容为 JSON。"""
        db = CacheDB(filename=db_file, auto_save=False)
        db.set("name", "alice")
        db.save()
        assert os.path.exists(db_file)
        with open(db_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data == {"name": "alice"}
        db.close()

    def test_load_restores_data(self, db_file):
        """save -> 新实例 load 后，数据应与保存前一致。"""
        db = CacheDB(filename=db_file, auto_save=False)
        db.set("city", "beijing")
        db.set("lang", "python")
        db.save()
        db.close()

        # 模拟程序重启：重新打开一个实例并手动加载磁盘数据
        db2 = CacheDB(filename=db_file, auto_save=False)
        db2.load()
        assert db2.get("city") == "beijing"
        assert db2.get("lang") == "python"
        db2.close()

    def test_auto_load_on_startup(self, db_file):
        """开启自动保存时，启动即从文件恢复数据（任务D）。"""
        db = CacheDB(filename=db_file, auto_save=False)
        db.set("token", "abc")
        db.save()
        db.close()

        # auto_save=True 的实例构造时会自动 load
        db2 = CacheDB(filename=db_file, auto_save=True, save_interval=30)
        assert db2.get("token") == "abc"
        db2.close()

    def test_empty_db_save_and_load(self, db_file):
        """空库保存与加载不应报错，恢复后仍为空。"""
        db = CacheDB(filename=db_file, auto_save=False)
        db.save()  # 空库也能保存
        db.close()

        db2 = CacheDB(filename=db_file, auto_save=False)
        assert db2.keys() == []
        db2.close()

    def test_load_missing_file_is_harmless(self, db_file):
        """文件不存在时 load 不应报错，按空库处理。"""
        db = CacheDB(filename=db_file, auto_save=False)
        # db_file 此时尚未创建
        assert db.keys() == []
        db.close()

    def test_periodic_save_runs(self, db_file):
        """定时持久化应按设定间隔自动执行（任务C）。"""
        # 用很短的间隔（0.3 秒）以便测试快速验证
        db = CacheDB(filename=db_file, auto_save=True, save_interval=0.3)
        db.set("tick", "1")
        time.sleep(0.8)  # 等待至少一次自动保存
        db.close()

        assert os.path.exists(db_file)
        with open(db_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data.get("tick") == "1"

    def test_corrupted_file_load_ignored(self, db_file):
        """损坏的 JSON 文件被忽略，不影响正常实例。"""
        with open(db_file, "w", encoding="utf-8") as f:
            f.write("{这不是合法JSON...")

        db = CacheDB(filename=db_file, auto_save=False)
        assert db.keys() == []  # 损坏被静默忽略，按空库处理
        db.close()
