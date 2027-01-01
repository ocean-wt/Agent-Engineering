# 第 47 章参考答案

## L1–L2

进程执行程序，工作目录为相对路径提供起点，容器可配置操作系统资源视图和限制。超时分支由父进程处理直接子进程，退出 with 时回收临时目录。父进程非正常终止可能遗留资源，需独立对账和租期机制，无法仅凭目录名判定过期。

## L3

在 render 的允许集合和命令行 choices 同时加入 empty。给该模式写入空字符串，在固定子程序中先读取输入，检查 `if not text.strip(): sys.exit(8)`，然后输出转换后的有效内容。将下面的方法加入现有测试类，tearDown 负责公共清理断言。

```python
def test_empty(self):
    self.assertEqual(render("empty", self.root), "exit=8")
    self.assertEqual(list(self.root.iterdir()), [])
```

也要保留拒绝未知模式的测试，不能为增加分支而放开任意输入。

### 可运行的计时与清理对照

把下面的代码另存为仓库根目录里的 `check_sandbox.py`，运行 `python -B check_sandbox.py`。实验只打印本机测量值，不能事先写死成某一毫秒数。

```python exercise
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from labs.sandbox import render

Path(".local/tmp").mkdir(parents=True, exist_ok=True)
with TemporaryDirectory(dir=".local/tmp") as folder:
    root = Path(folder)
    timings = []
    for i in range(6):
        start = perf_counter()
        result = render("normal", root)
        elapsed = (perf_counter() - start) * 1000
        assert result == "PAGES=20"
        assert not list(root.iterdir())
        timings.append(elapsed)
    print("first_ms", round(timings[0], 1))
    print("next_five_median_ms", round(median(timings[1:]), 1))
    for mode, expected in [("fail", "exit=7"), ("slow", "timeout")]:
        result = render(mode, root)
        assert result == expected
        assert not list(root.iterdir())
        print(mode, result, "clean")
```

最后两行应为 `fail exit=7 clean` 和 `slow timeout clean`。把后五次测量从小到大排列，排在第三位的数就是中位数。计时从调用 render 前到返回后，包含分配、启动、等待、回收，排除了后面的目录检查。要单独分析耗时，应在函数内部额外记录启动前、子进程返回后、离开 with 后的时间。

## L4–L5 与面试

每次 render 都新建进程，循环五次只测得连续创建，不能自称测试了常驻进程池。可分别记录首次、后续、超时和清理。无热池时写明尚未验证。可信本地脚本可用受控子进程，跨租户需按威胁模型选择加强容器或独立虚拟机并限制可见资源。复用时验证工作区与用户状态清除。快照反映过去的界面，订单、授权和已产生的外部动作都可能改变，提交前须重新核对。

[返回题目](../docs/sandbox.md)
