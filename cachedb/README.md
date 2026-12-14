# 实验4：Superpowers 七步标准流程 —— Python 缓存数据库

本项目使用 Python 实现了一个类 Redis 子集的内存缓存数据库，并包含 JSON 定时持久化功能。

## 目录结构
```
cachedb/
├── cacheDB.py            # 缓存数据库主类（任务一 + 任务二）
├── test_cachedb.py       # pytest 测试（16 个用例）
├── specs/
│   └── cacheDB_spec.md    # 设计规格文档
└── plans/
    └── cacheDB_plan.md   # 任务计划与验证报告
```

## 功能清单
**任务一（基础缓存）**：`set` / `get` / `delete` / `exists` / `keys` / `clear`
**任务二（持久化）**：`save` / `load` / 定时持久化线程 / 启动自动加载（可通过 `auto_save` 开关控制）

## 运行测试
```powershell
cd cachedb
# 注意：本机环境需禁用 pytest 插件自动加载，否则启动会卡住
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD="1"
python -m pytest test_cachedb.py -v
```
预期结果：**16 passed**。

## 快速使用示例
```python
from cacheDB import CacheDB

db = CacheDB(filename="cachedb_data.json", auto_save=True, save_interval=5)
db.set("name", "alice")
print(db.get("name"))      # alice
print(db.exists("name"))   # True
db.delete("name")
db.close()                 # 关闭前会自动保存一次
```
