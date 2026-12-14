# -*- coding: utf-8 -*-
"""
cacheDB.py —— 类 Redis 子集的内存缓存数据库（任务一：基础缓存版本）

本版本仅实现纯内存的基础键值操作，不含持久化功能。
"""

from __future__ import annotations

import threading
from typing import Dict, List, Optional


class CacheDB:
    """一个轻量的内存缓存数据库（纯内存存储）。"""

    def __init__(self) -> None:
        # 内部存储：键 -> 字符串值
        self._data: Dict[str, str] = {}
        # 可重入锁：保证字典读写的线程安全
        self._lock = threading.RLock()

    def set(self, key: str, value: str) -> bool:
        """设置键值对；键已存在则更新。始终返回 True。"""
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
