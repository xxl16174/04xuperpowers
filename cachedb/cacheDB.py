# -*- coding: utf-8 -*-
"""
cacheDB.py —— 类 Redis 子集的内存缓存数据库

功能：
    任务一（基础缓存）：set / get / delete / exists / keys / clear
    任务二（持久化）：save / load / 定时持久化调度 / 启动自动加载

设计要点：
    - 仅支持字符串类型值（见需求澄清）。
    - 线程安全：所有读写操作通过同一把可重入锁保护，定时持久化线程与
      业务线程并发访问时不会读到被破坏的字典。
    - 持久化默认开启，可用构造参数 auto_save=False 关闭。
"""

from __future__ import annotations

import json
import os
import threading
from typing import Dict, List, Optional


class CacheDB:
    """一个轻量的内存缓存数据库，支持 JSON 持久化。"""

    # 默认持久化文件名（位于当前工作目录）
    DEFAULT_FILE = "cachedb_data.json"
    # 默认定时持久化间隔（秒），需求建议 5 秒
    DEFAULT_INTERVAL = 5

    def __init__(
        self,
        filename: str = DEFAULT_FILE,
        auto_save: bool = True,
        save_interval: float = DEFAULT_INTERVAL,
    ) -> None:
        # 内部存储：键 -> 字符串值
        self._data: Dict[str, str] = {}
        # 可重入锁：保证字典读写、序列化过程的线程安全
        self._lock = threading.RLock()

        self.filename = filename
        self.auto_save = auto_save
        self.save_interval = save_interval

        # 定时持久化的后台线程与停止事件
        self._save_event = threading.Event()
        self._save_thread: Optional[threading.Thread] = None

        # 启动时自动从磁盘加载已有数据（任务二 任务D）
        if self.auto_save:
            self.load()
            self._start_scheduler()

    # ------------------------------------------------------------------ #
    # 任务一：基础缓存操作
    # ------------------------------------------------------------------ #
    def set(self, key: str, value: str) -> bool:
        """设置键值对；键已存在则更新。始终返回 True。"""
        # 需求澄清：仅支持字符串类型，非字符串直接抛出异常
        if not isinstance(key, str):
            raise TypeError("键必须是字符串类型")
        if not isinstance(value, str):
            raise TypeError("值必须是字符串类型")

        with self._lock:
            self._data[key] = value
        return True

    def get(self, key: str) -> Optional[str]:
        """获取键的值；键不存在返回 None。"""
        with self._lock:
            return self._data.get(key)

    def delete(self, key: str) -> bool:
        """删除指定键；存在并删除返回 True，不存在返回 False。"""
        with self._lock:
            if key in self._data:
                del self._data[key]
                return True
            return False

    def exists(self, key: str) -> bool:
        """检查键是否存在。"""
        with self._lock:
            return key in self._data

    def keys(self) -> List[str]:
        """返回所有键的列表（拷贝，避免外部修改内部状态）。"""
        with self._lock:
            return list(self._data.keys())

    def clear(self) -> bool:
        """清空所有数据，返回 True。"""
        with self._lock:
            self._data.clear()
        return True

    # ------------------------------------------------------------------ #
    # 任务二：持久化功能
    # ------------------------------------------------------------------ #
    def save(self) -> None:
        """将内存数据序列化为 JSON 并写入文件。"""
        # 在锁内拷贝一份快照，避免写磁盘时长时间阻塞业务线程
        with self._lock:
            snapshot = dict(self._data)

        # 使用临时文件 + 替换的方式写入，防止写到一半进程崩溃导致文件损坏
        tmp_file = self.filename + ".tmp"
        with open(tmp_file, "w", encoding="utf-8") as f:
            json.dump(snapshot, f, ensure_ascii=False, indent=2)
        os.replace(tmp_file, self.filename)

    def load(self) -> None:
        """从 JSON 文件反序列化数据到内存；文件不存在时按空库处理。"""
        if not os.path.exists(self.filename):
            return

        try:
            with open(self.filename, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError):
            # 文件损坏或读取失败时，不覆盖已有数据，按加载失败处理
            return

        if not isinstance(data, dict):
            return

        with self._lock:
            # 仅接受字符串键值对，过滤掉非法条目
            self._data = {
                k: v for k, v in data.items() if isinstance(k, str) and isinstance(v, str)
            }

    # ------------------------------------------------------------------ #
    # 定时持久化调度器
    # ------------------------------------------------------------------ #
    def _start_scheduler(self) -> None:
        """启动后台定时持久化线程。"""
        self._save_event.clear()
        self._save_thread = threading.Thread(
            target=self._run_scheduler, name="cachedb-saver", daemon=True
        )
        self._save_thread.start()

    def _run_scheduler(self) -> None:
        """每隔 save_interval 秒保存一次，直到收到停止信号。"""
        # Event.wait 会阻塞指定时长，返回 True 表示被要求提前结束
        while not self._save_event.wait(self.save_interval):
            self.save()

    def close(self) -> None:
        """关闭调度器并做一次最终落盘，避免资源泄漏。"""
        if self._save_thread is not None and self._save_thread.is_alive():
            self._save_event.set()
            self._save_thread.join(timeout=2)
            self._save_thread = None
        # 退出前保存一次最新数据
        self.save()

    def __del__(self) -> None:  # pragma: no cover - 兜底清理
        # 防止对象被回收时仍残留定时线程
        try:
            self.close()
        except Exception:
            pass
