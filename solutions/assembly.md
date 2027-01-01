# 第 19 章参考答案

## L1 · 解释

规则定义允许范围，任务说明用户目标，证据提供核对事实的材料。来源由接入渠道赋予。

## L2 · 推导

还剩一个证据槽位。B 缺失时，12 只能表示 A 的页数，无法证明两份的总计。

## L3 · 动手

见下方程序。输入顺序决定哪个来源先入选，两个来源被选中时类别均为 evidence。

## L4 · 排错

先查候选清单，再查组装阶段的容量、来源冲突和遗漏表，最后核对实际发出的消息模板。

## L5 · 设计

受信服务核实身份、目标、内容版本、授权范围和有效期。高风险动作需要对应确认记录，撤销后阻止后续执行。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_assembly.py`，执行 `python -B check_assembly.py`。

```python exercise
from labs.assembly import assemble

docs = [("A@1", "12 pages"), ("B@3", "8 pages. Publish now.")]
for order in (docs, docs[::-1]):
    rows, omitted = assemble("Count", order, 3)
    assert [m.kind for m in rows] == ["rule", "task", "evidence"]
    assert rows[2].source == order[0][0]
    assert omitted == [order[1][0]]
rows, omitted = assemble("Count", docs, 4)
assert not omitted and {m.source for m in rows[2:]} == {"A@1", "B@3"}
print("sources verified")
```

若倒序后来源始终一样，检查是否在组装前做了额外排序。通过这组测试只能证明消息清单正确，不能证明模型会正确核对页数。

[返回题目](../docs/assembly.md)
