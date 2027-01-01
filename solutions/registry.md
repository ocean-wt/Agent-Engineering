# 第 35 章参考答案

## L1 · 解释

受信平台注册接口，目录按当前范围展示，模型可提出调用，实际执行由平台再次校验并派发。

## L2 · 推导

只有 7 有效。这里采用严格小于，恰好等于截止时刻已失效。

## L3 · 动手

见核对程序。两个不同字段都被转换成同一个 A，并收到相同页数。

## L4 · 排错

给查询函数加计数，在发现后撤走权限，检查 PermissionError 和调用次数未增长两项证据。

## L5 · 设计

保留两个独立版本，共用内部适配器。记录各版本的调用量、失败原因和仍依赖旧版的调用方。完成迁移并验证可回退后再停止旧版。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_registry.py`，执行 `python -B check_registry.py`。

```python exercise
from labs.registry import Spec, register, call, discover

tools, calls = {}, []
def lookup(key):
    calls.append(key)
    return dict(id=key, pages=13, until=8)

for name, field in (("pages_v1", "file"), ("pages_v2", "document")):
    register(tools, name, Spec(field, "read"))
    assert call(tools, name, {field: "A"}, {"read"}, lookup, 7) == 13
assert "pages_v2" in discover(tools, {"read"})
try:
    call(tools, "pages_v2", {"document": "A"}, set(), lookup, 7)
except PermissionError:
    assert calls == ["A", "A"]
else:
    raise AssertionError("unexpected access")
print("two reads")
```

应打印 two reads。若出现第三次读取，检查权限复核与 fetch 的先后位置。

[返回题目](../docs/registry.md)
