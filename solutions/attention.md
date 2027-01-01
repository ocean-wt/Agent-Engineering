# 第 11 章参考答案

## L1 · 解释

Q 提出查询，K 参与匹配，V 提供混合内容。对每个查询分别沿可见键的位置维度归一化。

## L2 · 推导

无遮挡时各占一半，结果 10。因果遮罩仅保留第一个值，结果 12。

## L3 · 动手

两项相同，因权重和为 1，加权结果保持 7。用近似比较检查浮点结果。

## L4 · 排错

零的指数等于 1，仍参与分母。先排除未来位置，再对可见项归一化，用改变未来值的实验回归。

## L5 · 设计

完整分数项数变为四倍。对同一组输入验证遮罩和数值正确性，再实测峰值内存、首个 token 延迟与生成速度，留好原实现以便回退。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_attention.py`，执行 `python -B check_attention.py`。

```python exercise
from math import isclose
from labs.attention import attention, softmax

q = [[0, 0], [1, 0]]
k = [[1, 0], [0, 1]]
for mask in (False, True):
    for weights, value in attention(q, k, [7, 7], mask):
        assert isclose(sum(weights), 1)
        assert isclose(value, 7)
assert attention(q, k, [12, 80])[0][1] == 12
assert attention(q, k, [12, 80], False)[0][1] == 46
assert softmax([1000, 1000]) == [0.5, 0.5]
print("mask verified")
```

最后一项用很大的相同分数验证数值稳定性。若出现指数溢出，先检查取指数前是否已经减去本行最大值。

[返回题目](../docs/attention.md)
