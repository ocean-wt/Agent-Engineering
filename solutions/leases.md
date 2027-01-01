# 第 33 章参考答案

## L1 · 解释

任务号关联同一件业务，事件序号描述事实顺序，领取代次区分谁在本轮有权写入。重试可以换代次而不换任务号。

## L2 · 推导

续到 8，8 秒时严格小于已不成立，提交失败。7 秒提交仍可接受。

## L3 · 动手

令 A 在 5 再次领取，owner 相同但 epoch 从 1 变到 2。下面的核对程序还验证旧票不能续期。

## L4 · 排错

调用期间可能发生取消或接管。只做入口检查会把执行前的资格误用到返回时。外部副作用另需查回执。

## L5 · 设计

领取必须只允许一个竞争者成功递增代次。续期与提交都核对持有人、代次、时间和状态。取消只允许从非终态转移。每个动作都要检查事务提交结果。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_leases.py`，执行 `python -B check_leases.py`。

```python exercise
from labs.leases import Job

job = Job()
old = job.claim("A", 0)
new = job.claim("A", 5)
assert not job.renew(old, 6)
assert not job.finish(old, 6, "old")
assert job.finish(new, 7, "new")
assert not job.finish(new, 8, "duplicate")
print(old, new, job.state, job.result)
```

观察两张票里的姓名相同，后面的数字不同。最后只留下 done new。若只比较姓名，第一条旧票续期断言就会暴露问题。

[返回题目](../docs/leases.md)
