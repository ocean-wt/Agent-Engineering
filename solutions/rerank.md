# 第 21 章参考答案

## L1 · 解释

日期决定数字何时适用。切走日期，单独读到的 12 页就可能被当成现行值。

## L2 · 推导

不能。A2 只剩 1/4，落后于 B1 的 1/3，前两名是 A1 和 B1。

## L3 · 动手

使用删掉 A2 的语义榜，固定第 10 日，把候选数从 2 调为 3。断言引用从空变成 A2 的 20 页。

## L4 · 排错

核对查询日、时间边界、主题、候选中是否还有另一份有效报告。第 30 日是可复现的过期样例。

## L5 · 设计

在权威版本表执行区间冲突校验，按条款查全有效版本。遇到多份就拒绝自动引用，扩大 K 仍不能保证查全。

## 独立核对程序

把代码保存为仓库根目录的 `check_rerank.py`，在终端执行 `python -B check_rerank.py`。保留断言，避免使用会跳过断言的 `-O` 选项。

```python exercise
from labs.rerank import cite, fuse

ranks = (["A1", "B1", "A2"], ["A1"])
assert fuse(ranks)[0] == ["A1", "B1", "A2"]
assert cite(10, 2, ranks)[1] is None
assert cite(10, 3, ranks)[1] == ("A2", 20)
assert cite(30, 3, ranks)[1] is None
print("rerank verified")
```

看到 `rerank verified` 表示上述样本通过。这只验证给定榜单与日期下的引用。真实检索还需用问题集验证召回。

[返回题目](../docs/rerank.md)
