# 第 10 章参考答案

## L1 · 解释

编号用于查表，实际表示来自该模型训练出的向量与后续上下文计算。编号差值不提供语义距离。

## L2 · 推导

合并一次得到 [3, 2, 1, 0]，共 4 个。窗口 10 减固定开销 2 再减 4，正好剩 4。

## L3 · 动手

例如“告报A告报”。左右两段都是反序，中间 A 隔开了可能的合并位置。

## L4 · 排错

先比对模型与词表版本、特殊标记、对话模板、工具定义、历史消息和输出上限，再对照提供方实际用量。

## L5 · 设计

优先保留任务约束、必要来源与权限，先移除重复内容，再压缩可恢复历史并重算。若答案缺少证据，回到原始引用分段处理。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_tokens.py`，执行 `python -B check_tokens.py`。

```python exercise
from labs.tokens import budget, encode

assert encode("报告A告报") == [3, 2, 1, 0]
assert budget(encode("报告A告报")) == (4, "fit")
assert encode("告报A告报") == [1, 0, 2, 1, 0]
assert budget(encode("告报A告报")) == (3, "short")
assert budget(encode("报告A报告"), overhead=4) == (3, "short")
print("budget verified")
```

最后一条只增加格式开销。即使正文切分完全相同，实际请求结构也能改变预算结论。

[返回题目](../docs/tokens.md)
