# 第 17 章参考答案

## L1 · 解释

按已验证的角色去重，同一署名只占一个位置，两个不同角色且数字一致才能交稿。

## L2 · 推导

每次加一对二取余。四步后回到起点，分别为 0 和 1。

## L3 · 动手

见下方程序。检查指令内容和数量，重复投递也只有 editor 一条指令。

## L4 · 排错

检查原件版本、共用的提取过程、封面和页码口径。把一位复核者改成从原件独立提取，再用同一错例复测。

## L5 · 设计

保存稳定的业务键和提交意图。先按键查询编辑端回执，已成功就复用，不能确定则暂停核对。编辑端需要有防重复的约束。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_team.py`，执行 `python -B check_team.py`。

```python exercise
from labs.team import reviewers, coordinate, Vote

a, b = reviewers(9, 6, "v3")
assert coordinate([b, a, b], "v3") == ("ready", [("editor", "v3", 15)])
assert coordinate([a, a], "v3") == ("wait", [])
assert coordinate([a, b, Vote("sum", "v3", 16)], "v3") == ("conflict", [])
assert coordinate([a, b], "v4") == ("reject", [])
print("one editor")
```

应打印 one editor。若输出多条指令，先定位构造列表的语句有没有误放到循环内部。

[返回题目](../docs/team.md)
