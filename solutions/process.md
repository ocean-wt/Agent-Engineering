# 第 00 章参考答案

## L1 · 解释

文件保存指令，进程执行一次指令，终端让人输入和观察。同一终端可以先后启动多个进程。

## L2 · 推导

两次都得到 ('20', None)。如果在副本里做这个改动，要同时去掉没有函数体的 if 行，否则会出现缩进错误。

## L3 · 动手

在自己的仓库副本中把第 8 行改为 12+13。相应预期应改为字符串 25。先跑 save 再跑 memory，后者右侧仍要为 None。下面的核对程序针对未修改版。

## L4 · 排错

先检查执行的是哪种模式，再确认查找路径、写入回执和临时目录生命周期。退出码只说明运行方如何报告结束。

## L5 · 设计

保留输入版本、任务编号、最近已完成步骤和结果位置。重启后先验证能否读取且与版本相符。接收端尚未确认时显示待核对。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_process.py`，执行 `python -B check_process.py`。

```python exercise
from labs.process import experiment

assert experiment("save") == ("20", "20")
assert experiment("memory") == ("20", None)
print("two separate runs")
```

看到 two separate runs，表示先保存再执行纯内存模式也没有读到上一轮的文件。下一章将通过相同文件名解释原因。

[返回题目](../docs/process.md)
