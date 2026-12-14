# 缓存数据库设计规格文档（spec）

## 1. 背景与目标
实现一个类 Redis 子集的**内存缓存数据库** `CacheDB`，以 Python API 方式提供键值存取能力，
并在任务二增加 **JSON 定时持久化**，使数据在程序重启后可恢复。

## 2. 需求澄清（brainstorming 结论）
| 维度 | 结论 |
|------|------|
| 数据类型 | 仅支持字符串类型（key 与 value 均为 str） |
| 接口方式 | Python API（非命令行 / 非网络协议） |
| 错误处理 | 键不存在返回 None；类型错误等其它错误抛出异常 |
| 存储方式 | 任务一：纯内存存储；任务二：内存 + JSON 文件持久化 |

## 3. 基础操作接口（任务一）
| 方法 | 功能 | 返回值 |
|------|------|--------|
| `set(key, value)` | 设置键值对，键已存在则更新 | True |
| `get(key)` | 获取键的值，键不存在返回 None | value 或 None |
| `delete(key)` | 删除指定键 | True / False |
| `exists(key)` | 检查键是否存在 | True / False |
| `keys()` | 返回所有键的列表 | List[str] |
| `clear()` | 清空所有数据 | True |

## 4. 持久化接口（任务二）
| 方法 / 机制 | 描述 | 优先级 |
|------|------|--------|
| `save()` | 将内存数据序列化为 JSON 写入文件 | 高 |
| `load()` | 从 JSON 文件反序列化到内存 | 高 |
| 定时调度器 | 后台线程每 `save_interval` 秒自动保存（默认 5 秒） | 高 |
| 启动自动加载 | `__init__` 中当 auto_save=True 时自动 load | 高 |
| 开关控制 | 构造参数 `auto_save=True/False` 控制持久化启停 | 中 |

### 4.1 持久化约束
- 存储格式：JSON（`ensure_ascii=False`，保留中文）
- 文件名：`cachedb_data.json`（位于当前工作目录，可通过构造参数覆盖）
- 写入策略：临时文件 `cachedb_data.json.tmp` + `os.replace` 原子替换，避免写一半崩溃导致文件损坏
- 损坏处理：JSON 解析失败或文件缺失时按空库处理，不抛异常、不覆盖已有内存数据

## 5. 并发与线程安全
- 内部使用 `threading.RLock()` 保护 `_data` 字典的所有读写。
- `save()` 在锁内做字典快照后再写磁盘，避免长时间持锁阻塞业务线程。
- 定时线程为 daemon 线程；`close()` 通过 `Event` 通知退出并 `join`，避免资源泄漏。

## 6. 测试策略（TDD）
遵循 RED-GREEN-REFACTOR，测试覆盖：
- 基础操作正常路径与边界（键不存在、更新已存在键、清空）
- 非字符串类型抛出 TypeError
- save 落盘、load 恢复、启动自动加载、空库、损坏文件、定时触发
