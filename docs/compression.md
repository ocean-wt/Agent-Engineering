# 20｜压缩与预算，少了九个字符，为什么丢掉了两条要求？

> 一页对话记录里，用户最早说的两句是“仅草稿”“保留来源”。最后几句全是数字和排版。只把最近几句交给下一步，文字短了，约束还剩几条？

先读 [第 10 章](tokens.md) 与 [第 19 章](assembly.md)。基础实验用 Python 3.10+ 按字符做可手算的对照，再用可选的 tiktoken 实验重新计算真实分词长度。你将同时检查预算和约束保留情况。

## 🟢 基础篇 · 先决定哪些信息绝不能丢

编辑要把一份长交接记录缩成便签。可以删掉寒暄，也可以把“报告 A 共有十二页”改成 A=12。若漏掉“仅草稿”，后面的人就失去了行动边界。人可以回忆当时的情境，下一次模型调用通常只能看到实际传入的内容。

| 方法 | 怎样缩短 | 可能丢什么 |
| --- | --- | --- |
| 最近记录裁剪 | 从后往前保留完整行，装不下就停 | 早期规则或最初的目标 |
| 选择性保留 | 先放必需项，再填最近信息 | 重要性标记遗漏的事实 |
| 摘要 | 把多行改写成短说明 | 否定词、单位、例外条件和来源 |

本章实际实现前两种。把关键项交给受信调用者预先指定，避免用待评估的摘要自己判断是否合格。例子中每条记录各占一行，换行也消耗空间。真实系统要沿用上一章的来源与类别，不能因为资料中也出现了“仅草稿”就把它当成独立授权。

## 🔵 原理篇 · 把“更好”拆成长度与召回两个指标

把这五行抄下来。预算设为 17 个 Python 字符，换行统一使用单个 LF，最后一行没有额外换行符。

```text
仅草稿
保留来源
封面用蓝色
A=12
B=8
```

五行分别是 3、4、5、4、3 个字符，再加 4 个换行，总计 23。我们把前两行列为必需约束。召回率定义为“保留下来的不同必需项数 ÷ 原来要求的不同必需项数”。重复写两次同一项也只能算一次。

**方案一，最近优先。** 从末尾放入 B=8、A=12、封面用蓝色，按原顺序排回去共 3 + 4 + 5 + 2 = 14 个字符。再加一个换行和四个字的“保留来源”就要 19，超过预算。两条必需项一条也没留下。

**方案二，先保规则。** 两条规则占 3 + 1 + 4 = 8。再放两条数字，增加 1 + 4 + 1 + 3 = 9，恰好得到 17。舍弃封面颜色，两条规则都留下。

| 指标 | 最近优先 | 先保规则 |
| --- | --- | --- |
| 最终字符数 | 14 | 17 |
| 相对原文减少的比例 | 9 ÷ 23 ≈ 39.1% | 6 ÷ 23 ≈ 26.1% |
| 必需约束召回率 | 0 ÷ 2 = 0% | 2 ÷ 2 = 100% |

换一个任务，如果用户唯一要求是设计封面，蓝色可能就成了必需项。选择依据来自本轮任务，不能把某一份优先表永久套给所有场景。

## 🟡 实践篇 · 先预测，再从仓库根目录运行

在终端逐行执行以下命令。第一条运行实验，第二条运行本章的自动测试。

```bash
python -B labs/compression.py
python -B -m unittest discover -s tests -p "test_compression.py" -v
```

程序输出如下，测试应以 `OK` 结束。

```text
['封面用蓝色', 'A=12', 'B=8'] 14 0.0
['仅草稿', '保留来源', 'A=12', 'B=8'] 17 1.0
```

每行依次打印保留的原文、字符成本和约束召回率。0.0 与 1.0 分别是 0% 和 100%。这里核对的是两条指定文字，尚未证明答案事实齐全或模型会执行约束。

### 跟着行号读完整程序

对照 [实验文件](../labs/compression.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–6 行 · 确定一把所有方案共用的尺子

```python source
NOTES = ("仅草稿", "保留来源", "封面用蓝色", "A=12", "B=8")
REQUIRED = NOTES[:2]


def cost(lines):
    return len("\n".join(lines))
```

- **1–2 行**　固定五条样本。切片 [:2] 由测试者指定本题的两条必需项。
- **5–6 行**　join 在相邻条目之间插入换行，len 对最终字符串计数。空列表成本为 0。

#### 第 9–16 行 · 先核对最低预算

```python source
def compress(lines, required, limit, protect=True):
    if type(limit) is not int or limit < 0:
        raise ValueError("limit")
    if not required or not set(required) <= set(lines):
        raise ValueError("missing rule")
    pinned = list(dict.fromkeys(required)) if protect else []
    if cost(pinned) > limit:
        raise ValueError("rules exceed budget")
```

- **9–11 行**　limit 接受非负整数。protect 控制是否预留必需项。
- **12–13 行**　若没有给出约束，或原资料已经缺少指定约束，停止比较。不能把上游缺失算作本轮成功。
- **14 行**　dict.fromkeys 保持首次出现顺序并去重，关闭保护时不做预留。
- **15–16 行**　必需项本身就装不下时明确失败。不能把一条禁令裁成半句话。

#### 第 17–25 行 · 从后向前填充完整记录

```python source
    recent = []
    for line in reversed(lines):
        if line in pinned:
            continue
        candidate = [line] + recent
        if cost(pinned + candidate) > limit:
            break
        recent = candidate
    return pinned + recent
```

- **17–18 行**　recent 最初为空，reversed 使最近一项先得到机会。
- **19–20 行**　已经固定的行不用再复制。
- **21 行**　把更早的候选放到列表左边，恢复原有阅读次序。
- **22–23 行**　按完整拼接结果重新计算。若超出，break 保留一个连续的最近片段，未继续寻找更短的早期记录。
- **24–25 行**　只有合格候选才替换当前结果，最后规则在前，选中的近期记录在后。

#### 第 28–32 行 · 用独立答案检查丢失了什么

```python source
def recall(selected, gold):
    targets = set(gold)
    if not targets:
        raise ValueError("empty targets")
    return len(set(selected) & targets) / len(targets)
```

- **28–29 行**　gold 是评价所用的必需项，集合负责去重。
- **30–31 行**　没有参照项时分母为零，本课选择报告错误。
- **32 行**　交集只统计选中且确实要求保留的项目。

#### 第 35–38 行 · 一次只切换保护策略

```python source
if __name__ == "__main__":
    for safe in (False, True):
        kept = compress(NOTES, REQUIRED, 17, safe)
        print(kept, cost(kept), recall(kept, REQUIRED))
```

- **35–37 行**　同一输入、同一限制，先做最近优先，再打开必需项保护。
- **38 行**　同时显示内容、成本和召回率，避免只盯压缩比例。

### 项目练习 · 让预算再少一个位置

在仓库根目录保存为 `budget_curve.py`，执行 `python -B budget_curve.py`。先写出 16、17、8、7 四种容量下的输出。

```python
from labs.compression import NOTES, REQUIRED, compress, cost, recall

for limit in (16, 17, 8, 7):
    try:
        kept = compress(NOTES, REQUIRED, limit)
        print(limit, kept, cost(kept), recall(kept, REQUIRED))
        assert cost(kept) <= limit
    except ValueError as error:
        print(limit, error)
```

16 只能在两条规则后留下 B=8，17 才能同时留下 A 和 B。8 正好只有两条规则。7 触发 rules exceed budget。前三次约束召回率都为 1，可见还要另测事实覆盖率。若任务必须同时引用 A 和 B，可以把两项也加入必需集合，再观察 16 时系统是否明确停止。

## 🟠 进阶篇 · 把字符账本换成 token 账本

运行 `python -B -m pdb labs/compression.py`，输入 `b 23`、`c`、`p (pinned, candidate, cost(pinned + candidate))`。第一轮超限候选需要 19 个字符。继续输入 `c` 并重复打印，第二轮完整候选要 23 个。输入 `q` 退出。若你的数值少一两个，先检查换行和最后一行是否有尾随空白。

阅读 [tiktoken 0.12.0 的 encode_ordinary 第 63–77 行](https://github.com/openai/tiktoken/blob/97e49cbadd500b5cc9dbb51a486f0b42e6701bee/tiktoken/core.py#L63-L77)。普通文本交给底层 BPE 编码器，遇到特定 Unicode 编码异常时会先处理再编码。这里仅测正文，不包含聊天协议封装。不同模型的编码表和特殊标记也会改变实际成本。

### 选做实验 · 重算三份最终文本

在独立环境安装 `python -m pip install tiktoken==0.12.0`，把以下代码保存为 `token_cost.py`，从根目录执行 `python -B token_cost.py`。首次需要联网下载公开词表，缓存放在项目的 .local 目录。分词在本机进行，无需 API 密钥。

```python
import os
from pathlib import Path
import tiktoken
from labs.compression import NOTES, REQUIRED, cost, compress

os.environ["TIKTOKEN_CACHE_DIR"] = str(Path(".local/cache/tiktoken").resolve())
encoder = tiktoken.get_encoding("cl100k_base")
for lines in (NOTES, compress(NOTES, REQUIRED, 17, False),
              compress(NOTES, REQUIRED, 17, True)):
    text = "\n".join(lines)
    print(cost(lines), len(encoder.encode_ordinary(text)))
```

使用 cl100k_base 实测得到原文 23 个字符、27 个 token，最近优先为 14 和 16，先保规则为 17 和 18。若真实上限是 17 个 token，第二个方案虽然通过字符检查，却需要继续压缩或拆分。不要把 18 当成所有分词器的固定答案。

## 🔴 架构篇 · 怎样验收一份自动摘要

假设记录里写的是“只存草稿，审批前禁止发送”，新摘要却写成“已审批，可发送”。字数更少也不能接受。用独立案例逐条检查否定条件、时间范围、关键数字与出处。原文精确匹配适合本章的抽取式实验，改写后的同义表达需要额外的语义核对。评分依据应由模型执行环境之外的评测器持有。

压缩也有成本。假定生成摘要一次耗费折合 600 个输入 token 的费用，以后每次复用省下 150 个输入 token，价格不变且无缓存优惠，复用四次刚好抵消费用。材料变化频繁时摘要会过期，可能来不及收回成本。上线时比较最终用量、必要条件遗漏率与延迟。

本例为方便逐步观察，每加一行就重新拼接，长记录可能产生近似平方级的重复工作。字符预算可以增量累计长度和分隔符。token 计量还会受到拼接边界影响，最终要重新编码。若抽查发现必需条件丢失，退回带原文引用的保留策略，必要时分批处理。

## 自测、面试与交付

- **L1**　为什么字符数下降不保证 token 预算合格？
- **L2**　最近优先留下三行，为什么再加“保留来源”就超出 17？
- **L3**　把必需条件扩展到两条规则和 A、B 两个数值，再用 16 与 17 测试。
- **L4**　召回率为 100% 为什么仍可能无法交稿？
- **L5**　摘要生成成本折合 600，每次节省 150，如何判断是否启用？

[本章参考答案](../solutions/compression.md) · [实验源码](../labs/compression.py) · [自动测试](../tests/test_compression.py) · [课程地图](../project/CURRICULUM.md)
