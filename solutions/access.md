# 第 50 章参考答案

## L1 · 解释

读写是分别授予的操作。受信程序为 input 和 preview 选择真实路径，任务只提供约定的名称。

## L2 · 推导

原估算 480 MiB，加 120 MiB 得 600 MiB。额外日志、系统占用需另行预算。

## L3 · 动手

下面的程序让第一次写入缺少依赖，第二次按顺序完成，再核对原件。

## L4 · 排错

拒绝只阻止后续动作。检查写入事件是否发生在拒绝之前，并分清暂存文件与已交付文件。

## L5 · 设计

先确定允许发出的最少片段和服务目标，取得对应授权，通过受控出口发送。只读输入、任务私有输出保持不变。授权撤回后停止发出新请求并核对在途结果。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_access.py`，执行 `python -B check_access.py`。

```python exercise
from labs.access import run

r = ("read", "input")
w = ("write", "preview")
c = ("connect", "web")
assert run([w]) == (["missing input"], "pages=20", None)
assert run([r, w]) == (["read", "written"], "pages=20", "PAGES=20")
assert run([r, c, w])[2] is None
assert run([r, w, c])[2] == "PAGES=20"
assert run([("write", "input")])[1] == "pages=20"
print("input unchanged")
```

应打印 input unchanged。测试覆盖的是程序主动执行的规则，不能据此给任意外部程序授予运行权限。

[返回题目](../docs/access.md)
