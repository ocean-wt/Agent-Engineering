# 第 32 章参考答案

## L1 · 解释

只按会话和序号查找，月报的 1 会撞上周报的 1。需要一个能区分业务工作的任务标识。

## L2 · 推导

长度为 0、0、2、4。第 1 条到达时能连上 2，最后又连上 4。

## L3 · 动手

给任务甲传 2，再给乙传 1。甲仍然等待，只有甲的 1 能释放甲的 2。见下方断言。

## L4 · 排错

拒绝覆盖并保留原值。核对任务归属、分配序号的记录和版本。按到达时间覆盖会让相同历史得到不同结果。

## L5 · 设计

读出已确认的投影和位点，从下一条顺序回放。回放器不接外发工具。状态与位点一起落库，未知外部结果按业务回执核对。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_events.py`，执行 `python -B check_events.py`。

```python exercise
from pathlib import Path
from tempfile import TemporaryDirectory
from labs.events import record

Path(".local/tmp").mkdir(parents=True, exist_ok=True)
with TemporaryDirectory(dir=".local/tmp") as folder:
    db = Path(folder) / "test.db"
    assert record(db, "a", 2, "saved") == []
    assert record(db, "b", 1, "start") == ["start"]
    assert record(db, "a", 2, "saved") == []
    assert record(db, "a", 1, "start") == ["start", "saved"]
    print("isolated")
```

只有最后一条甲任务记录能填上甲的空位。看到 isolated 表示四次检查通过。若改用一个全局编号字典，第三次就可能把乙的 start 接到甲的 saved 上。

[返回题目](../docs/events.md)
