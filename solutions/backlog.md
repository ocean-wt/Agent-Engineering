# 第 04 章参考答案

## L1 · 解释

队列保留先后，集合用于按编号查询。二者保存的信息不同。

## L2 · 推导

先记录 duplicate B，再 retry B，然后 done A、done B。因为失败的 B 被排到尾部。

## L3 · 动手

本批所有请求都合法且会排空时，可数 duplicate 事件。出现真正的拒收或取消后还要分别记录原因。

## L4 · 排错

同名项反复加入集合仍是一项。需要检查成功事件的次数，再核对真实业务结果和回执。

## L5 · 设计

增加执行中状态和领取代次。检查重复与领取任务要原子完成。租约失效的旧执行者不能再提交。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_backlog.py`，执行 `python -B check_backlog.py`。

```python exercise
from labs.backlog import dispatch

done, trace = dispatch(["B", "B", "A"], ["B"])
assert trace == [("duplicate", "B"), ("retry", "B"), ("done", "A"), ("done", "B")]
assert done == {"A", "B"}
print(sum(kind == "duplicate" for kind, key in trace))
```

预期打印 1。若把重试放回队头，完成顺序会改变，第一条断言将先失败。

[返回题目](../docs/backlog.md)
