# 第 37 章参考答案

## L1 · 解释

接收数据的位置、留存条款和可用能力可能不同。接口格式一样也要核对具体部署。

## L2 · 推导

只剩 70 毫秒。90 毫秒大于 70，即使有 4 分也不能选。

## L3 · 动手

在本地首选停机、余额 3 分的情况下断言选中值为空，cloud 的拒绝原因为 policy。

## L4 · 排错

本例只保留首条拒绝原因，离线判断先执行。若需统计所有不合格维度，另做诊断，继续保证拒绝生效。

## L5 · 设计

重新核验权限、能力、剩余预算与时限，明确旧输出的处理方法。任一项未知就暂停。用一次首选故障演练证明回退也经过检查。

## 独立核对程序

把代码保存为仓库根目录的 `check_routing.py`，在终端执行 `python -B check_routing.py`。保留断言，避免使用会跳过断言的 `-O` 选项。

```python exercise
from labs.routing import route

private = {"local"}
offline = {"primary"}
name, why = route(private, offline, 3, 100)
assert name is None and why["cloud"] == "policy"
assert route(private, offline, 4, 70)[1]["backup"] == "late"
assert route(private, offline, 4, 90)[0] == "backup"
assert route({"local", "remote"}, offline, 3, 100)[0] == "cloud"
print("routing verified")
```

看到 `routing verified` 表示上述样本通过。部署价格为假设值。真实网关还要用实际账单校验成本估计。

[返回题目](../docs/routing.md)
