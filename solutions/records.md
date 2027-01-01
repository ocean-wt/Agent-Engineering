# 第 02 章参考答案

## L1 · 解释

列表保留到达顺序和重复项，字典通过编号访问当前值。相同键会覆盖，所以写入之前要查重。

## L2 · 推导

空表先变成 {"A": 0}，再变成 {"A": 0, "B": 8}，总数为 8。不能把零当成缺失。

## L3 · 动手

整数分支检查 0 到 9999，字符串分支先限制长度再转数值。若四位限制指字符数，00008 即使数值合法也要拒绝。测试 9999、10000、空串和带零输入。

## L4 · 排错

A、A 是两项但只覆盖一个编号。更隐蔽的是 A、B、A 被覆盖后也可能显示两项。必须分开做重复检测和完整性校验。

## L5 · 设计

接入层比对来源版本与时间，拒绝不符合要求的结果。任务层决定重新请求还是暂停。不能把旧值作为默认成功结果。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_records.py`，执行 `python -B check_records.py`。

```python exercise
from labs.records import total

assert total([("A", 0), ("B", "08")]) == 8
for case in [[], [("A", 0), ("A", 1)], [("A", 8), ("B", True)]]:
    try:
        total(case)
    except ValueError as error:
        print(error)
    else:
        raise AssertionError("invalid input accepted")
```

正常案例安静通过。随后依次打印 missing report、duplicate report 和 invalid pages。最后的 else 属于 try，在没有异常时执行，用于捕捉误放行。

[返回题目](../docs/records.md)
