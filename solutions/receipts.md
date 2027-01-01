# 第 38 章参考答案

## L1 · 解释

前者没有获取可靠结果，后者拿到了允许解释为当时未见记录的有效回执。两者都不直接授权重新写入。

## L2 · 推导

其余字段合法时依次为 invalid、saved、stale。年龄分别为负一、五、六秒。

## L3 · 动手

给成功回执加一段 note，精确比较返回值是否只有 saved 和页数。将页数改成字符串后应没有数值。

## L4 · 排错

检查客户端抛出的异常类型。HTTPX 使用自己的 TimeoutException 层级，需在适配器显式转换或分别处理。

## L5 · 设计

已有可信证据表明操作已发生，业务又要求撤回，且有相应授权时，登记独立补偿操作并追踪结果。原操作仍未知时先查账。

## 独立核对程序

把代码保存为仓库根目录的 `check_receipts.py`，在终端执行 `python -B check_receipts.py`。保留断言，避免使用会跳过断言的 `-O` 选项。

```python exercise
from labs.receipts import verify, reconcile

row = dict(task="d", state="saved", at=95, pages=20, note="extra")
assert verify(row, "d", 100) == ("saved", 20)
assert verify(dict(row, pages="20"), "d", 100) == ("invalid", None)
assert verify(row, "d", 101) == ("stale", None)
def slow(task):
    raise TimeoutError
assert reconcile(slow, "d", 100) == ("unknown", None)
print("receipts verified")
```

看到 `receipts verified` 表示上述样本通过。这些判断不证明远端写入具有幂等性。

[返回题目](../docs/receipts.md)
