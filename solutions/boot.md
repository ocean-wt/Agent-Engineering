# 第 51 章参考答案

## L1 · 解释

应用可能仍在加载，文件和依赖也可能尚未就绪。要让业务探测验证最小可用能力。

## L2 · 推导

30 加 max(80,110) 加 40、60、20，共 260 毫秒，关键路径改走网络。

## L3 · 动手

默认并行完成时刻为 230。本例包含截止时刻本身，因此依次返回 assign 和 late。

## L4 · 排错

磁盘降至 20 后，汇合仍要等 50 毫秒的网络，较原来的 80 只缩短 30。

## L5 · 设计

在同一负载和隔离需求下对比端到端分位延迟、失败率、内存与空闲成本、设备兼容性和回收证据。无法满足强制边界的方案应先排除。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_boot.py`，执行 `python -B check_boot.py`。

```python exercise
from labs.boot import Plan, timeline, admit

spans = timeline(Plan())
assert admit(spans, 230, True) == "assign"
assert admit(spans, 229, True) == "late"
assert admit(spans, 250, False) == "hold"
assert timeline(Plan(network=110))["probe"][1] == 260
assert timeline(Plan(disk=20))["probe"][1] == 200
print("critical path verified")
```

若网络变慢后结果仍是 230，请检查汇合点是否只依赖磁盘。这里验证的是计算模型，部署时需另取真实时间戳和健康证据。

[返回题目](../docs/boot.md)
