# 第 20 章参考答案

## L1 · 解释

分词取决于编码表和前后内容。先按实际模型重新编码组装后的请求，再扣除输出预留量。

## L2 · 推导

三行原来占 14，新行多一个换行和四个字符，总计 19。

## L3 · 动手

下方核对程序固定四条信息。16 时必需项本身就放不下，17 刚好容纳。

## L4 · 排错

只核对了列入分母的约束。数字、来源、版本或否定条件可能未覆盖，模型也可能没有遵循输入。

## L5 · 设计

同价假设下复用四次持平，第五次起才有净节省。还需检查摘要有效期、生成延迟及漏项风险。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_compression.py`，执行 `python -B check_compression.py`。

```python exercise
from labs.compression import NOTES, REQUIRED, compress, cost, recall

gold = REQUIRED + ("A=12", "B=8")
try:
    compress(NOTES, gold, 16)
except ValueError as error:
    assert str(error) == "rules exceed budget"
else:
    raise AssertionError("lost a required line")
kept = compress(NOTES, gold, 17)
assert cost(kept) == 17 and recall(kept, gold) == 1
assert recall(compress(NOTES, REQUIRED, 16), gold) == 0.75
print("four items verified")
```

最后一条用四项严格标准重新评价原来的两规则策略，能揭露缺掉的 A。

[返回题目](../docs/compression.md)
