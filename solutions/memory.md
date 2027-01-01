# 第 22 章参考答案

## L1 · 解释

前者留在当前任务，后者可以进入待确认队列。只有符合授权条件才进入长期记录。

## L2 · 推导

0、1、1。第一次没有写入，第二次建键，第三次命中同一键和相同内容。

## L3 · 动手

固定用户、空间和值，只把来源从 m7 改为 m8。拿 m7 的快照批准 m8，检查返回 denied 且字典为空。

## L4 · 排错

比较已存记录和候选的五个字段。完全相同应得到 same，仅来源变化也要复核。不要先删旧记录。

## L5 · 设计

用数据库唯一约束与事务替代字典的先查后写。冲突后读取胜出的记录，相同则复用，不同则保留旧值并转人工。

## 独立核对程序

把代码保存为仓库根目录的 `check_memory.py`，在终端执行 `python -B check_memory.py`。保留断言，避免使用会跳过断言的 `-O` 选项。

```python exercise
from labs.memory import propose, save

a, b = [propose("u1", "work", s, "Always use bullets") for s in ("m7", "m8")]
db = {}
assert save(db, b, a, "u1", "work") == "denied"
assert not db
assert save(db, a, a, "u1", "work") == "saved"
assert save(db, b, b, "u1", "work") == "review"
assert list(db.values()) == [a]
print("memory verified")
```

看到 `memory verified` 表示上述样本通过。这里没有运行真实授权服务、持久化索引或遗忘流程。

[返回题目](../docs/memory.md)
