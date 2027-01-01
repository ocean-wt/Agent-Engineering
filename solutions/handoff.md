# 第 34 章参考答案

## L1 · 解释

快照记录中断位置所需的线索，调度记录给出当前有效范围，回执陈述结果归属和内容。

## L2 · 推导

合计是有损信息。12 加 8 和 11 加 9 均为 20，无法用总数反推输入。

## L3 · 动手

见核对程序。每轮从完整快照生成新副本，只删一个键。

## L4 · 排错

暂停并尝试在权限仍有效的条件下恢复原版。若原版已经按要求删除，则报告无法复原。使用 v2 需要重新确定范围。

## L5 · 设计

可复用经过核实的输入版本和已确认业务回执。重核环境归属、租约、挂载、权限和在途效果，给新尝试分配独立标识。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_handoff.py`，执行 `python -B check_handoff.py`。

```python exercise
import json
from labs.handoff import pack, resume

active = dict(task="T", version="v1", box="lab")
raw = pack(**active)
store = {("T", "v1"): (12, 8), ("T", "v2"): (11, 9)}
reply = dict(active, pages=20)
for field in active:
    copy = json.loads(raw)
    del copy[field]
    assert resume(json.dumps(copy), active, store, reply) == ("missing " + field, None)
assert resume(raw, active, store, dict(reply, version="v2")) == ("receipt version", None)
assert resume(raw, active, store, reply) == ("verified", 20)
print("v1 verified")
```

若最后两项都得到 verified，检查回执的版本判断是否还在数值复算之前。

[返回题目](../docs/handoff.md)
