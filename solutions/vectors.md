# 第 12 章参考答案

## L1 · 解释

点积等于两向量长度的乘积乘以夹角余弦。正比例缩放会改变点积数值，方向与余弦保持不变。

## L2 · 推导

C 为 1，A 为 0.8，B 为 0。归一化后第二分量就是本题得分。

## L3 · 动手

下面使用 [3,4] 与 [30,40]。两个向量分别除以 5 和 50，得到同一单位向量。

## L4 · 排错

零向量没有确定方向，强行赋零可能让它超过有效的负分候选。应分开记录并调查产生原因。

## L5 · 设计

使用同一版本的精确结果作为近邻参照，另用人工标注评价业务相关性。比较召回、延迟、资源与访问范围，保留回退路径。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_vectors.py`，执行 `python -B check_vectors.py`。

```python exercise
from labs.vectors import unit, search

assert unit([3, 4]) == unit([30, 40])
docs = {"A": [3, 4], "B": [1, 0], "C": [0, 2]}
assert search([0, 1], docs, 3) == [("C", 1.0), ("A", 0.8), ("B", 0.0)]
try:
    unit([0, 0])
except ValueError as error:
    assert str(error) == "invalid length"
else:
    raise AssertionError("zero vector accepted")
print("ranking verified")
```

请同时检查数值与文档编号。只检查分数可能漏掉索引行号映射错误。

[返回题目](../docs/vectors.md)
