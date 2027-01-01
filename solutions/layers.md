# 第 09 章参考答案

## L1 · 解释

镜像提供起点，实例持有配置与私有修改，进程是实例里实际执行的程序。停止后可以保留实例的可写层。

## L2 · 推导

共享这台虚拟机中的 Linux 来宾内核。另一台虚拟机可以使用另一个来宾内核，底层仍可能共享物理设备。

## L3 · 动手

下方程序分别传入两个新字典，然后再用同一个字典创建第三个实例做对照。

## L4 · 排错

重启可能沿用原可写层，重建只使用镜像和显式接入的存储。先查实例标识及挂载来源。

## L5 · 设计

工具放固定镜像，原件用只读输入，临时内容放任务私有区，正式成品写入可核对回执的持久存储。回收时先验证成品可找回。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_layers.py`，执行 `python -B check_layers.py`。

```python exercise
from labs.layers import IMAGE, Instance

left, right = {}, {}
a, b = Instance(left), Instance(right)
a.start()
b.start()
a.write("draft", "kept")
assert b.read("draft") is None
c = Instance(left)
c.start()
assert c.read("draft") == "kept"
assert IMAGE["draft"] == "base"
print("separate and shared")
```

若 b 也能读到 kept，检查是否把同一个字典同时传给了两个实例。

[返回题目](../docs/layers.md)
