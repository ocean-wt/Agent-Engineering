# 第 52 章参考答案

## L1 · 解释

快照保存某个时点的基线，空闲实例已准备但未分配，使用中的实例已绑定具体任务与租户。带租户内容的状态不能直接作为公共起点。

## L2 · 推导

0.6 × 30 + 0.4 × 230 = 110 毫秒。只代表这两种固定耗时下的均值。

## L3 · 动手

见下方程序。污染后领取应抛出 discarded，待发实例被移出空闲池。

## L4 · 排错

强制终止、主机失联、远端接口失败都可能让资源继续存在。通过租约到期、独立回收和再次查询核对，无法确认时隔离。

## L5 · 设计

核对到达峰值、补货速度、活跃上限、命中率和高分位延迟。按每台 256 MiB，扩容多占 2 GiB，需再检查租户隔离和回退路径。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_pool.py`，执行 `python -B check_pool.py`。

```python exercise
from labs.pool import Pool

pool = Pool(1)
pool.idle[0]["draft"] = "old"
try:
    with pool.acquire("B"):
        raise AssertionError("dirty workspace assigned")
except RuntimeError as error:
    assert str(error) == "discarded"
assert not pool.idle
with pool.acquire("B") as (box, mode, ms):
    assert (mode, ms) == ("cold", 230)
    assert box == {"tool": "v1", "tenant": "B"}
print("clean baseline")
```

这里第二次领取才走冷启动。第一次明确拒绝污染实例，有助于调用者定位基线异常。

[返回题目](../docs/pool.md)
