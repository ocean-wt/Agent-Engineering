# 07｜数据契约，同样是 20，为什么有一份要退回？

> 报告工具有时返回数字 20，有时返回文字 "20"，还有一次把另一项任务的 20 发给你。三份都能显示在界面上，哪一份可以拿去计算？

先读 [第 02 章](records.md) 和 [第 06 章](http_api.md)。基础实验只需要 Python 3.10+。学完后你能把一条接收规则写成代码，指出拒绝发生在语法、字段还是业务归属这一步。

## 🟢 基础篇 · 从快递单认识 JSON、YAML 和 Schema

寄件人和收件人需要约定表格。哪些栏必须填，几件货要填数字，订单号必须对应这次托运。数据契约就是双方对结构、含义和出错处理的约定。人可以猜“二十”指件数还是重量，程序不应该在没有约定时猜测单位。

下面的 JSON 表示一个对象。花括号包住一组键值，键用双引号括起来，逗号分隔各项。数字没有引号，文本有引号。JSON 还可以表示数组、布尔值和空值。

```json
{"version": 1, "task": "T", "pages": 20}
```

同一组数据也可以写成 YAML。它常用于人维护的配置，用换行分隔条目，用缩进表达层级。看起来像数字的标识符应显式加引号，比如 "001"。不同解析器和规范版本对某些未加引号的标量可能有不同解释。

```yaml
version: 1
task: "T"
pages: 20
```

| 层次 | 负责什么 | 典型反例 |
| --- | --- | --- |
| 解析器 | 把文本还原成对象 | 少了右花括号 |
| Schema（模式） | 描述对象的字段、类型、取值限制 | 少了 pages 或传来布尔值 |
| 业务校验 | 结合本次任务和证据判断能否使用 | 当前要 T，却收到 S |
| 来源核对 | 判断材料是否可信且未过期 | 昨天的 20 页被当作今天的结果 |

本章 version 表示接口格式版本，和材料修订号是两回事。表里最后一层需要可信来源和时效记录，三字段练习没有提供这些信息。

## 🔵 原理篇 · 把“看着没问题”拆成一组可验证的条件

我们明确约定 v1 只接收三个键。任务号为非空白字符串。页数以页为单位，使用大于零的整数字面量，暂不支持空报告。发送者若要表示“还没查到”，应返回独立的失败状态，不能编造页数。

```text
文本 → 解析并检查重复键 → 对象 → 必需键齐全 → 拒绝多余键
     → 格式版本与字段类型正确 → 和当前任务匹配 → 交出页数
```

设收到的键集合为 K，要求的键集合为 R。R 包含于 K 只能证明没漏填。多一个 note 时仍然满足它。严格模式还要 K 包含于 R，两者合起来就是 K = R。分两步检查是为了先告诉读者具体漏了哪个字段。

有两个容易忽视的反例。第一，Python 中 `isinstance(True, int)` 为真，若只检查大于零，真值可能冒充一页。第二，重复写两次 pages 时，普通字典构造可能只剩最后一个值。等到字典生成完再数键，已经找不回第一次填的数字。需要在键值对还保留顺序时检查。

## 🟡 实践篇 · 先预测，再从仓库根目录运行

在终端逐行执行以下命令。第一条运行实验，第二条运行本章的自动测试。

```bash
python -B labs/contracts.py
python -B -m unittest discover -s tests -p "test_contracts.py" -v
```

程序输出如下，测试应以 `OK` 结束。

```text
20
'20' pages
True pages
0 pages
```

首行是可交给后续计算的页数。剩下三行依次展示文字、真值和零被拒绝。这里打印的是解码前用来造样本的 Python 值及出错字段，单引号有助于看出字符串与数字的差异。

### 跟着行号读完整程序

对照 [实验文件](../labs/contracts.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–10 行 · 在生成字典前抓住重复值

```python source
import json


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate " + key)
        obj[key] = value
    return obj
```

- **1 行**　引入 JSON 标准库。
- **4–6 行**　pairs 是对象里保留出现次序的键值对。先建立空字典，逐对取出键和值。
- **7–8 行**　第二次遇到同一个键，立刻抛异常并附上字段名。
- **9–10 行**　只登记第一次出现的键，最后返回字典。

#### 第 13–21 行 · 分别报告解码、缺失和多余

```python source
def check(raw, expected):
    data = json.loads(raw, object_pairs_hook=unique)
    if type(data) is not dict:
        raise ValueError("object")
    for key in ("version", "task", "pages"):
        if key not in data:
            raise ValueError("missing " + key)
    if set(data) != {"version", "task", "pages"}:
        raise ValueError("extra field")
```

- **13 行**　raw 是收到的文本，expected 由发起任务的一方提供。
- **14 行**　object_pairs_hook 让解析器把键值对交给 unique，嵌套对象也会经过它。
- **15–16 行**　JSON 列表可以解析成功，但本接口要求对象。
- **17–19 行**　按固定顺序检查三个必需键。使用 in 区分没有填写和填了空值。
- **20–21 行**　字典转集合只留下键。多出的字段在这版契约中会被拒绝。

#### 第 22–31 行 · 检查具体数值与任务

```python source
    if type(data["version"]) is not int or data["version"] != 1:
        raise ValueError("version")
    if type(data["task"]) is not str or not data["task"].strip():
        raise ValueError("task")
    pages = data["pages"]
    if type(pages) is not int or pages <= 0:
        raise ValueError("pages")
    if data["task"] != expected:
        raise ValueError("wrong task")
    return pages
```

- **22–23 行**　版本必须是整数 1，真值和其他版本都不接受。
- **24–25 行**　先判断字符串类型，再检查去掉两端空白后是否仍有内容。这里没有替用户更改原编号。
- **26–28 行**　取出页数，用严格类型和正数两道条件，拒绝浮点、布尔和非正数。
- **29–31 行**　与外部传入的目标任务做精确比较，通过后只向下游交付页数。

#### 第 34–40 行 · 只改一个输入

```python source
if __name__ == "__main__":
    for item in (20, "20", True, 0):
        text = json.dumps(dict(version=1, task="T", pages=item))
        try:
            print(check(text, "T"))
        except ValueError as error:
            print(repr(item), error)
```

- **34–36 行**　依次替换 pages 的值，先用 dumps 生成真正的 JSON 文本。
- **37–38 行**　通过检查就打印返回值。
- **39–40 行**　捕获预期的输入错误，使用 repr 展示各个测试值，继续观察下一组。

### 项目练习 · 做一张退件记录表

保存为 `reject.py`，在仓库根目录运行 `python -B reject.py`。先为三行输入分别写出你预计看到的字段名。

```python
from labs.contracts import check

samples = [
    '{"version":1,"task":"T"}',
    '{"version":1,"task":"S","pages":20}',
    '{"version":1,"task":"T","pages":20,"pages":25}',
]
for raw in samples:
    try:
        print(check(raw, "T"))
    except ValueError as error:
        print(error)
```

应依次得到 missing pages、wrong task、duplicate pages。给第一条补入 `"pages":20`，注意前面需要逗号。只修第一条时后两条仍应被拒绝。第三条要直接保留原始文本，若先用字典造样本，重复键可能在进入测试前就消失。

## 🟠 进阶篇 · 对照成熟校验器再检查一遍

阅读 [python-jsonschema 的第 289–321 行](https://github.com/python-jsonschema/jsonschema/blob/78968204376ecb3a0bf2fc42d08aecfd275729e0/jsonschema/_keywords.py#L289-L321)。type 委托校验器判断类型，properties 只对已经存在的属性递归，required 单独报告缺失。只写 properties 无法保证对方一定传来 pages。额外键还需显式限制。

选做实验使用 PyYAML 6.0.3 和 jsonschema 4.23.0。若已有这两个包可直接运行。否则可在联网环境的仓库根目录执行 `python -m pip install --target .local/contract-libs PyYAML==6.0.3 jsonschema==4.23.0`。把下面程序保存为 `schema_demo.py`，执行 `python -B schema_demo.py`。

```python
import sys
sys.path.insert(0, ".local/contract-libs")
import yaml
from jsonschema import Draft202012Validator

schema = {
    "type": "object",
    "properties": {"version": {"const": 1}, "task": {"type": "string"},
                   "pages": {"type": "integer", "minimum": 1}},
    "required": ["version", "task", "pages"],
    "additionalProperties": False,
}
validator = Draft202012Validator(schema)
item = yaml.safe_load('version: 1\ntask: "T"\npages: 20')
for data in (item, dict(item, task="S"), dict(item, pages=20.0), {"task": "T"}):
    print(validator.is_valid(data))
```

输出依次为 True、True、True、False。第二个通过说明结构检查没有拿到当前任务。第三个通过是因为 JSON Schema 以数学值判断整数，20.0 没有小数部分，本课的 Python 接口另有更严格的输入表示要求。选做程序只读给定的 YAML 样本，没有实现重复键策略。

执行 `python -B -m pdb labs/contracts.py`，输入 `b 27`、`c`、`p (pages, type(pages))`。再交替输入 `c` 和打印命令，观察字符串、布尔值分别在哪轮出现。用 `q` 退出。

## 🔴 架构篇 · 严格拒绝还是允许新字段

如果收发两端一起发布，严格模式能及时发现字段拼错。若十个独立客户端需要逐步升级，先部署能识别 v1 和 v2 的接收端，再逐步切换发送者。以 1000 条请求为例，若 70 条带了新字段而接收端仍只支持严格 v1，单这一项就可能让 70 ÷ 1000 = 7% 的请求被拒绝。分版本监控分母，避免总量掩盖某一端的问题。

复杂嵌套结构优先采用成熟的 Schema 校验器并复用实例。限制输入大小和深度，解析后由工具接入层核对来源、版本、归属和有效期。出错时返回可定位的字段与原因，日志避免保存整个请求。出现大面积不兼容时先切回旧发送格式，保留两版样本作为回归用例。

## 自测、面试与交付

- **L1**　JSON、YAML 与 Schema 各自负责什么？
- **L2**　为什么只验证必需键仍可能接受拼错的额外字段？
- **L3**　为缺字段、页数为真值和任务号不符各写一个断言。
- **L4**　为何构造一个含重复键的 Python 字典，测试却没有报重复？
- **L5**　要增加可选字段 lang，接收端和发送端该按什么顺序上线？

[本章参考答案](../solutions/contracts.md) · [实验源码](../labs/contracts.py) · [自动测试](../tests/test_contracts.py) · [课程地图](../project/CURRICULUM.md)
