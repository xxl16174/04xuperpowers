# 任务计划文档（writing-plans）

> 每个任务均控制在 2-5 分钟可完成的粒度，遵循"测试先行、完成验证"两条铁律。

## 任务一：基础缓存数据库（分支 feature/basic-cache）

| 编号 | 任务 | 完成标准（验证点） |
|------|------|--------------------|
| 1 | 创建 `CacheDB` 基础类框架 | 可实例化，持有内部 `_data` 字典与锁 |
| 2 | 实现 `set(key, value)` | 设置成功返回 True，已存在键被更新 |
| 3 | 实现 `get(key)` | 存在取值，不存在返回 None |
| 4 | 实现 `delete(key)` | 删除存在键返回 True，不存在返回 False |
| 5 | 实现 `exists(key)` | 正确判断存在性 |
| 6 | 实现 `keys()` | 返回所有键的拷贝列表 |
| 7 | 实现 `clear()` | 清空后 keys() 为空 |

## 任务二：持久化功能（分支 feature/persistence）

| 编号 | 任务 | 完成标准（验证点） |
|------|------|--------------------|
| A | 实现 `save()` | 数据序列化为 JSON 文件，原子写入 |
| B | 实现 `load()` | 从 JSON 反序列化，文件缺失/损坏按空库处理 |
| C | 实现定时持久化调度器 | 后台线程按间隔自动 save，可关闭 |
| D | `__init__` 启动自动加载 | auto_save=True 时构造即 load |
| E | 持久化单元测试 | 文件创建、数据一致、空库、损坏文件用例通过 |
| F | 集成测试 | 保存 -> 模拟重启 -> 加载完整闭环验证 |

## 执行记录（subagent-driven-development）
- 每个任务完成后执行 `pytest` 自检，确认 GREEN 后再进入下一任务。
- 最终结果：**16 passed**（9 个基础 + 7 个持久化用例）。

## 验证报告（finishing-a-development-branch）
- 运行命令：`pytest test_cachedb.py -v`（需 `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` 规避环境插件干扰）
- 结果：`16 passed in ~1.2s`，全部通过。
