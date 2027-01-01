# 第 36 章参考答案

## L1 · 解释

同一帧可能带有最后一段文字。先交出增量，随后再发出终止事件。

## L2 · 推导

增量协议依次拼接，得到 220。累计协议用最新快照替换，得到 20。

## L3 · 动手

核对程序用单帧和双帧两种输入，均应产生一个 delta 和一个 end。

## L4 · 排错

保留已显示的部分文字、最后收到的事件、请求编号及 incomplete 状态。等待策略决定是否重新生成，不标记任务已完成。

## L5 · 设计

先明确接口类型、字段、增量语义和授权范围，再覆盖正常、空帧、截断、缺结束、提供方报错、超时取消和不支持的能力。验证错误原因能追溯且敏感内容已脱敏。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_adapters.py`，执行 `python -B check_adapters.py`。

```python exercise
from labs.adapters import Event, adapt

mock = [{"text": "25", "done": True, "done_reason": "stop"}]
local = [{"response": "25", "done": False},
         {"response": "", "done": True, "done_reason": "stop"}]
expected = [Event("delta", "25"), Event("end", "stop")]
assert list(adapt("mock", mock)) == list(adapt("ollama", local)) == expected
assert list(adapt("ollama", local[:1]))[-1] == Event("error", "incomplete")
assert list(adapt("mock", [{"error": "busy"}])) == [Event("error", "busy")]
print("events aligned")
```

事件层对照通过仅说明这些样本的映射正确。真实接入仍需实际服务验证请求、连接、取消和完整协议。

[返回题目](../docs/adapters.md)
