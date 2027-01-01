# 第 53 章参考答案

## L1 · 解释

前者限制某次等待，后者限制整个任务，包括之前的尝试和退避。

## L2 · 推导

第一次花 40，退避 10，只余 24。服务需要 25，最终在第 74 毫秒停止。

## L3 · 动手

准备四个 503，每次 10 毫秒，预算给 200。检查状态为 limit、轨迹长 3、第四个事件未被读取。

## L4 · 排错

429 要求等 30 毫秒。已用 5，等待完成后不剩时间，程序没有执行这次等待。

## L5 · 设计

把尝试关联到任务号，统计每个任务的下游调用总数，按层回放同一次故障。统一尝试上限，同时比较失败率与尾部延迟。

## 独立核对程序

把代码保存为仓库根目录的 `check_retry.py`，在终端执行 `python -B check_retry.py`。保留断言，避免使用会跳过断言的 `-O` 选项。

```python exercise
from labs.retry import query, p95

events = iter([(503, 10)] * 4)
status, elapsed, trace = query(events, 200)
assert (status, elapsed, len(trace)) == ("limit", 60, 3)
assert next(events) == (503, 10)
assert query(iter([(200, 55), (200, 25)]), 74)[0] == "deadline"
assert p95([70, 60] + [10] * 18) == 60
print("retry verified")
```

看到 `retry verified` 表示上述样本通过。模拟时钟说明等待如何相加，真实 P95 要从足够数量的任务记录计算。

[返回题目](../docs/retry.md)
