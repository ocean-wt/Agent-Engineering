# 第 01 章参考答案

## L1 · 解释

解释器按参数找到程序，运行中的相对路径从进程的 cwd 出发。启动时可以单独指定两者。

## L2 · 推导

不考虑符号链接时，分别为 /x/z/a 和 /z/a。后者从根开始。

## L3 · 动手

在第 20 行加入 ("c", "0")，运行默认 compare()，预期 ["12", "8", "0"]。要让 second=False 仅跳过 b，条件要改为 name != "b" or second。

## L4 · 排错

不能。非严格解析可能保留不存在的尾部，且即便存在也可能没有读取权限。应处理实际打开时的异常。

## L5 · 设计

只读输入按版本共享，结果以任务号分开，切换前保留旧版映射。出现交叉读取立即停止派发并核查归属。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_paths.py`，执行 `python -B check_paths.py`。

```python exercise
from pathlib import Path, PurePosixPath
from labs.paths import compare

before = Path.cwd()
assert compare() == ["12", "8"]
assert compare(False) == ["12", "missing"]
assert Path.cwd() == before
assert PurePosixPath("/work/a") / "/z/a" == PurePosixPath("/z/a")
print("paths verified")
```

最后出现 paths verified，说明调用者目录保持不变，第二个文件缺失时也没有误读第一份。

[返回题目](../docs/paths.md)
