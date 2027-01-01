# 第 13 章参考答案

## L1 · 解释

字节可能只包含半条消息，完整非空增量才提供可显示文字，终止记录提供停止证据。服务端首个 token 需要另外计量。

## L2 · 推导

首段仍是 40 毫秒，完整结束改为 150 毫秒。

## L3 · 动手

核对程序把所有字节放到第 90 毫秒一次交付。正文和原因保持，首段时刻变成 90。

## L4 · 排错

先确认服务是否发出终止记录，再检查传输和解析器是否完整收到最后的换行。不要凭语句读起来完整就补写 stop。

## L5 · 设计

分别记录排队、预填充、首段可见、解码、输出长度和最后一帧的时刻。固定输入与生成上限，比较各阶段分布，再决定是否回退接口或生成配置。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_stream.py`，执行 `python -B check_stream.py`。

```python exercise
from labs.stream import sample, replay

chunks = sample()
whole = b"".join(data for _, data in chunks)
assert replay([(90, whole)]) == ("共20页", 90, 90, "stop")
assert replay(chunks[:-1] + [(150, chunks[-1][1])]) == ("共20页", 40, 150, "stop")
assert replay(chunks[:-1]) == ("共20页", 40, None, "incomplete")
assert replay(chunks[:1]) == ("", None, None, "incomplete")
print("stream verified")
```

合并字节块后首段文字的到达时刻改变了。只比较全文相同会漏掉用户实际看到的延迟变化。

[返回题目](../docs/stream.md)
