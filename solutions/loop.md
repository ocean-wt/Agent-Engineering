# 第 14 章参考答案

## L1–L2

read B 是动作，8 页是观察。按文件编号去重，三次 A 仍缺 B。倒序依次为 `{B:8}`、`{B:8,A:12}`、提交 20。两次决策用完就停在第二项，状态为 limit。

## L3 独立策略

```python
from labs.loop import run

def reverse(notes, mode):
    for key in ("B", "A"):
        if key not in notes:
            return {"op": "read", "key": key}
    return {"op": "finish", "total": sum(notes.values())}

status, log = run(policy=reverse)
assert status == "done" and log[0]["key"] == "B"
assert log[-1]["total"] == 20
```

## L4 诊断

在给 event 写入 observed 之后、开启下一轮之前比较前一条。若 `len(trace) >= 2` 且前一条的 key、observed 分别等于当前 key、value，则返回 stalled。旧版 repeat 三次 read 到 limit，新版两次 read 到 stalled。测试里原先对 repeat 的两个断言要随新契约更新，另保留预算 1 的 limit 用例。普通异步任务状态 pending 可能连续两轮相同，需保留截止时间与退避。

### 把改动做成可重复的对照

先把下面的程序保存为仓库根目录中的 `check_loop.py`，运行 `python -B check_loop.py`。它给固定只读案例加了一个记录器，先观察原程序第三次发起请求时看到了什么。修改执行器时再按前一段把检查放在第二次观察后，才能直接返回 stalled，避免多请求一次策略。

```python exercise
from labs.loop import decide, run

calls = []

def watch(notes, mode):
    calls.append(notes.copy())
    return decide(notes, mode)

status, events = run("repeat", policy=watch)
assert (status, len(events)) == ("limit", 3)
assert calls == [{}, {"A": 12}, {"A": 12}]
assert events[0]["observed"] == events[1]["observed"] == 12
print(calls)
```

输出 `[{}, {'A': 12}, {'A': 12}]`。从第三次调用的输入可以倒推出第二次读取没有新增信息。注意输入相同无法单独证明动作相同，完整判断还要核对事件里的编号和观察值。若要求改完后验证 stalled，可在本地副本的第 47 行之后、同一缩进下插入以下逻辑。

```python
if len(trace) >= 2:
    prev = trace[-2]
    if prev.get("key") == key and prev.get("observed") == value:
        return "stalled", trace
```

改完后把上面测试里的预期更新为 `("stalled", 2)` 和 `[{}, {"A": 12}]`。再断言 `run("normal")[0] == "done"` 和 `run("repeat", 1)[0] == "limit"`。只用旧测试验证新行为会误判，先写清哪些旧预期需要变化。

## L5 与面试

读取先按租户验证资料范围，汇合只接受各自有效的回执。发送前再验证目的地、内容版本和授权，发送已生效后取消无法收回。超时案例可以把任务设为 30 秒，单次模型最多 8 秒，工具最多 3 秒，每次派发取单步上限与剩余时间的较小值。未知写入先查回执。满分方案要说明等待中的取消传播、失败日志和审批失效条件。

[返回题目](../docs/loop.md)
