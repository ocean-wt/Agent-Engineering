# 第 18 章参考答案

## L1 · 解释

意图在发出请求之前登记。发出前崩溃和成功后未写回执都会留下相同的意图记录。

## L2 · 推导

状态回到 ready，已经使用两次，下一步为 review。只有 intent 扣减尝试次数。

## L3 · 动手

下方程序在原列表后分别追加 found、absent，并检查原前缀重放的结果不变。

## L4 · 排错

先查看第三条是否为允许的核对结论。新 intent 表明缺少上次的确定结论，检查日志完整性、规则版本和权威回执。

## L5 · 设计

每次恢复都可能误以为还有完整预算。保存已消费序号、状态与计数并原子更新，回放剩余后缀时只应用一次。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_history.py`，执行 `python -B check_history.py`。

```python exercise
import json
from labs.history import replay

prefix = ["intent", "timeout"]
assert replay(json.dumps(prefix)) == ("unknown", 1, "reconcile")
assert replay(json.dumps(prefix + ["found"])) == ("done", 1, "stop")
assert replay(json.dumps(prefix + ["absent"])) == ("ready", 1, "send")
assert replay(json.dumps((prefix + ["absent"]) * 2)) == ("ready", 2, "review")
assert replay(json.dumps(prefix)) == ("unknown", 1, "reconcile")
print("history verified")
```

首尾断言一致，说明本例的状态只从传入的历史和预算重建。实际操作是否生效仍需查看外部记录。

[返回题目](../docs/history.md)
