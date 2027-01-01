# 第 07 章参考答案

## L1 · 解释

JSON 与 YAML 表示数据，Schema 描述可接受的结构。当前任务是否匹配还需要外部业务信息。

## L2 · 推导

检查必需键只保证它们都出现。若已有全部必需键又多了拼错的键，需要额外限制才能拒绝。

## L3 · 动手

核对程序用三份文本分别触发 missing pages、pages 和 wrong task。

## L4 · 排错

字典中相同的键只占一个位置，先构造字典会丢掉旧值。直接传原始文本，在构造对象时检查重复键。

## L5 · 设计

先更新接收端并验证新旧样本，再逐步让发送端增加字段。严格 v1 仍在线时可协商版本或维持旧格式，拒绝率异常时撤回新发送。

## 独立核对程序

把下面的代码保存为仓库根目录的 `check_contracts.py`，执行 `python -B check_contracts.py`。

```python exercise
from labs.contracts import check

cases = [
    ('{"version":1,"task":"T"}', "missing pages"),
    ('{"version":1,"task":"T","pages":true}', "pages"),
    ('{"version":1,"task":"S","pages":20}', "wrong task"),
]
for raw, reason in cases:
    try:
        check(raw, "T")
    except ValueError as error:
        assert str(error) == reason
    else:
        raise AssertionError("accepted invalid input")
assert check('{"task":"T","pages":25,"version":1}', "T") == 25
print("contract checked")
```

正常样本故意交换了字段顺序，检查规则仍应成立。漏掉异常时 else 分支会让测试失败。

[返回题目](../docs/contracts.md)
