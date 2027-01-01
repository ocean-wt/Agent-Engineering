# 第 15 章参考答案

## L1 · 解释

A、B 没有互相依赖。total 要等两份证据，缺一份时未满足计数仍大于零。

## L2 · 推导

两人同时开始，最慢的 B 花 7 秒，再加 3 秒得到 10 秒。串行则要 12 秒。

## L3 · 动手

把校验和预览各自的前置写成 total。归档的前置写成两个不同名字。核对下面代码的最后两批。

## L4 · 排错

不行。刚领完一批还没报完成时，就绪表为空，仍有任务在途。对比 is_active、已派发清单和确认日志。若漏掉回执，应先查任务状态。

## L5 · 设计

按资料版本标记关联节点。A 变化使汇总、校验、预览、归档失效，未变更的 B 只有来源、版本与授权都匹配时才能保留。外发动作先对账。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_planning.py`，执行 `python -B check_planning.py`。

```python exercise
from labs.planning import plan

g = {"A": [], "B": [], "total": ["A", "B"],
     "check": ["total"], "preview": ["total"],
     "archive": ["check", "preview"]}
assert plan(g) == [["A", "B"], ["total"], ["check", "preview"], ["archive"]]
print(plan(g))
```

最后一批只有 archive。将 preview 的前置改为 archive 再运行，应报循环依赖。恢复后重测。

[返回题目](../docs/planning.md)
