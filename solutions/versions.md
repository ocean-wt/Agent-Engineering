# 第 03 章参考答案

## L1 · 解释

依次改变工作文件、暂存内容、本地历史和远端引用。最后一步还要求存在远端和相应权限。

## L2 · 推导

会记录 read，除非再次暂存或使用改变选取范围的提交方式。save 仍是未暂存的工作文件变化。

## L3 · 动手

在练习目录执行 git -C review add report.txt。两边 M 都到第一列。再分别运行 git -C base diff --cached 和 git -C review diff --cached，对照新增行。

## L4 · 排错

不能。已经暂存的改动要看 git diff --cached，未跟踪文件要看 git status。没有远端更新也不代表没有本地提交。

## L5 · 设计

不能。历史与接口仍需集成。先约定输入输出，再分别运行专题测试和组合测试。语义不兼容即使文本可以自动合并也要阻止发布。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_versions.py`，执行 `python -B check_versions.py`。

```python exercise
from labs.versions import demo

notes = demo()
assert notes == {"main": "base", "engine": "read", "platform": "save"}
assert len(set(notes.values())) == 3
print("three versions")
```

需要 Git 2.28+。看到 three versions 证明三份快照内容符合预期。要证明两个功能分支有同一父提交，还需要按实践篇查看历史图。

[返回题目](../docs/versions.md)
