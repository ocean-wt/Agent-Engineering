# 第 49 章参考答案

## L1 · 解释

可见描述画面，焦点描述接收输入的位置。同一可见窗口里也有多个控件。

## L2 · 推导

其他条件成立时先返回 pause: window，版本比较发生在焦点之前。恢复版本后仍需重新检查焦点。

## L3 · 动手

用 replace 只改 generation。相同设备名称无法证明分配资格连续，预期暂停并核实设备。

## L4 · 排错

不能。上下文只能说明驱动当前指向哪一类界面，无法单独证明前台窗口、业务版本、目标控件和授权都匹配。

## L5 · 设计

若控制方能证明尚未派发，显示未执行并等待重查。已派发却没有回执时记录未知，按业务任务号核对或让用户接管，暂停重试。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_focus.py`，执行 `python -B check_focus.py`。

```python exercise
from dataclasses import replace
from labs.focus import View, decide

v = View("lab", 1, "notes", "native", "draft", 2, "title")
for change in ({"generation": 2}, {"revision": 3}, {"focus": "body"}):
    result = decide(v, replace(v, **change), 2, 5, True)
    assert result.startswith("pause:")
    print(result)
assert decide(v, v, 2, 5, True) == "would type"
```

三个变化分别得到 device、window、focus 暂停原因。末尾的成功对照防止“全部拒绝”也被误判为正确。

[返回题目](../docs/focus.md)
