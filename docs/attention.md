# 11｜Transformer 与注意力，第一个位置为什么不能看第二个位置？

> 两张卡片分别写着 12 和 8。我们让第一个位置平均参考两张卡，得到 10。打开因果遮罩后，它只能输出 12。第二个位置却仍然输出约 10.679。究竟哪一步改变了？

先读 [第 10 章](tokens.md)。你只需会乘法、加法和查表。基础实验用 Python 3.10+ 标准库手写单头注意力，再选做一次 PyTorch 对照。12 和 8 只是方便观察的数值特征，本章的运算目标是混合信息，不负责计算总页数。

## 🟢 基础篇 · 把一次查资料拆成三个问题

在资料室里，你会拿着一个问题，比较每份材料的索引，最后读出内容。注意力也把这三件事分开。区别在于它可以按不同权重同时吸收多份材料，权重由向量计算得到。

| 符号 | 中文与英文 | 负责的事 | 本课形状 |
| --- | --- | --- | --- |
| Q | 查询 Query | 这个位置想找什么特征 | 两个位置，每个有两个数 |
| K | 键 Key | 这个位置能和什么查询匹配 | 两个位置，每个有两个数 |
| V | 值 Value | 匹配以后取出什么内容 | 每个位置一个数 |
| 权重 | Attention weights | 各个可见位置分别占多大比例 | 每行之和为 1 |

向量可以先理解成按顺序放好的一行数，矩阵就是把许多行排起来。点积的做法是对应位置相乘再相加。比如 [1, 2] 和 [3, 4] 的点积是 1 × 3 + 2 × 4 = 11。点积大意味着在当前表示和尺度下分数较高，向量长度也会影响分数。

### Transformer 里还有哪些步骤

以常见的解码器模型为例。词表编号查出嵌入向量，模型通过位置编码或旋转等机制表示顺序。每一层用学到的投影把隐藏表示变换为 Q、K、V。自注意力让各位置从同一序列读取信息。多头注意力让多组投影分别计算，拼接后再做输出投影。

逐位置的前馈网络进一步变换特征，残差连接给原表示保留一条相加路径，归一化帮助控制数值尺度。多层堆叠后，输出层为词表中的候选编号打分。注意力在可见位置之间分配权重，最终生成则在词表上选择编号，两步归一化的对象不同。本章单独取出其中一个头，直接提供 Q、K、V。

## 🔵 原理篇 · 用纸笔算出第二行的 10.679

先把输入抄在纸上，行号从 1 开始。代码里的下标从 0 开始。

| 位置 | 查询 Q | 键 K | 值 V |
| --- | --- | --- | --- |
| 1 | [0, 0] | [1, 0] | 12 |
| 2 | [1, 0] | [0, 1] | 8 |

**第一步，算匹配分。** 拿第二行查询 [1, 0] 分别和两个键做点积，得到 [1, 0]。键的维度 d 是 2。每个分数除以 √2，得到约 [0.7071, 0]。矩阵写法中的 QKᵀ 就是把每个查询和每个键都做一次这样的点积。

为什么除以 √d？在一个简化假设下，各乘积项独立、均值为零、方差为 1。相加 d 项，方差变成 d，典型波动尺度变成 √d。缩放可以减少维度增大时分数过分拉开、权重过早集中在单一位置的情况。真实训练数据并不严格满足上述假设。

**第二步，决定谁可见。** 用前缀预测下一个编号时，第一个位置只能读到自己，第二个位置可以读到自己和第一项。如果训练时让第一项看到第二个输入，它就提前拿到了本来要预测的内容。因果遮罩把未来位置排除在归一化之外。训练能并行计算多行，每一行仍只读取自己的前缀。

```text
             键 1      键 2
查询 1        可见      屏蔽
查询 2        可见      可见
```

**第三步，把分数换成份额。** Softmax 对每个分数取指数，再除以所有可见项的指数之和。第二行两个指数约为 2.0281 和 1，第一项占 2.0281 ÷ 3.0281 ≈ 0.6698，第二项约占 0.3302。第一行若两项都可见，分数为 [0, 0]，指数相等，各占一半。只允许看自己时，唯一可见项权重为 1。

**第四步，混合数值。** 第二行使用未舍入的权重，0.66976155 × 12 + 0.33023845 × 8 ≈ 10.679046。第一行无遮挡为 10，有遮罩为 12。两项权重非负且和为 1，因此本例单个标量输出必在 8 到 12 之间。这个范围检查不适用于后续加上残差和输出投影的完整层。

## 🟡 实践篇 · 先预测，再从仓库根目录运行

在终端逐行执行以下命令。第一条运行实验，第二条运行本章的自动测试。

```bash
python -B labs/attention.py
python -B -m unittest discover -s tests -p "test_attention.py" -v
```

程序输出如下，测试应以 `OK` 结束。

```text
causal False
[0.5, 0.5] 10.0
[0.6698, 0.3302] 10.679
causal True
[1.0, 0.0] 12.0
[0.6698, 0.3302] 10.679
```

每行先给两个位置的权重，再给混合结果。第一行的变化验证可见范围，第二行不变是因为它本来就能看到两个位置。只在打印时舍入，手算最后几位有细小差异属于正常情况。

### 跟着行号读完整程序

对照 [实验文件](../labs/attention.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–8 行 · 让指数计算保持稳定

```python source
from math import exp, sqrt


def softmax(scores):
    peak = max(scores)
    terms = [exp(s - peak) for s in scores]
    total = sum(terms)
    return [t / total for t in terms]
```

- **1 行**　exp 计算自然指数，sqrt 计算平方根。
- **4–6 行**　对每项减去最大分数再取指数。所有指数等比例缩小，最终份额不变，最大指数为 1。
- **7–8 行**　计算分母后逐项相除。这里假定分数有限且至少有一项可见。

#### 第 11–18 行 · 先检查形状，防止悄悄丢列

```python source
def attention(queries, keys, values, causal=True):
    n = len(queries)
    if not n or len(keys) != n or len(values) != n:
        raise ValueError("length")
    width = len(queries[0])
    if not width or any(len(row) != width for row in [*queries, *keys]):
        raise ValueError("width")
    rows = []
```

- **11–14 行**　本例限定自注意力的查询、键和值拥有相同且非零的位置数。
- **15–17 行**　取查询宽度，核对每个查询和键都一样宽。否则 zip 会在较短向量结束时提前停下。
- **18 行**　rows 保存每个位置的完整权重和输出。

#### 第 19–28 行 · 按行完成打分、遮罩和混合

```python source
    for i, q in enumerate(queries):
        end = i + 1 if causal else n
        scores = []
        for k in keys[:end]:
            dot = sum(a * b for a, b in zip(q, k))
            scores.append(dot / sqrt(width))
        weights = softmax(scores)
        mixed = sum(w * v for w, v in zip(weights, values[:end]))
        rows.append((weights + [0.0] * (n - end), mixed))
    return rows
```

- **19–20 行**　i 从 0 开始。因果模式取到 i + 1 之前，刚好包括当前位置。关闭时可看全部 n 项。
- **21–22 行**　每行重新创建列表，只枚举可见的键。
- **23–24 行**　zip 把对应维度配成一对，逐项乘积求和，再按维度平方根缩放。
- **25 行**　只用可见分数计算 Softmax，未来项不会进入分母。
- **26 行**　把权重与对应标量值相乘后求和。V 为向量时每个分量都要这样算。
- **27–28 行**　为了便于显示，在权重末尾给不可见位置补零，随后返回各行。

#### 第 31–37 行 · 一次只改一个开关

```python source
if __name__ == "__main__":
    q = [[0, 0], [1, 0]]
    k = [[1, 0], [0, 1]]
    for mask in (False, True):
        print("causal", mask)
        for weights, value in attention(q, k, [12, 8], mask):
            print([round(w, 4) for w in weights], round(value, 4))
```

- **31–33 行**　给出固定查询与键，避免随机参数干扰判断。
- **34–36 行**　先不遮罩，再只看前缀。两轮使用完全相同的 V。
- **37 行**　权重与结果显示到最多四位小数，内部值继续保持原精度。

### 项目练习 · 改动未来位置，看过去会不会变

保存为 `future.py`，执行 `python -B future.py`。把第二项从 8 放大到 80，第一项保持 12。若第一位置真的看不到未来，预期哪一项输出必须不变？

```python
from labs.attention import attention

q = [[0, 0], [1, 0]]
k = [[1, 0], [0, 1]]
for mask in (False, True):
    first = [attention(q, k, [12, v], mask)[0][1] for v in (8, 80)]
    print(mask, first)
    assert first == ([12, 12] if mask else [10, 46])
```

没有遮罩时第一行从 10 变为 46。有遮罩时仍为 12。常见错误是把未来分数直接设为 0 再做 Softmax。因为 exp(0) = 1，被屏蔽位置仍会分走权重。可在归一化前排除它，或对相应分数加负无穷。全行都被屏蔽时要另外定义处理方式。

## 🟠 进阶篇 · 用框架结果和条件断点互相核对

阅读 [PyTorch 2.6.0 的缩放点积注意力等价实现第 5732–5757 行](https://github.com/pytorch/pytorch/blob/1eba9b3aa3c43f86f4a2c807ac8e12c4a7767340/torch/nn/functional.py#L5732-L5757)。先根据查询末维计算缩放系数，再用下三角可见区域构造偏置。矩阵乘法后加上偏置，在最后一维做 Softmax，再乘 V。它是文档中的等价表达，实际后端可能采用融合内核，未必把整张分数表写入显存。

在终端运行 `python -B -m pdb labs/attention.py`，输入 `b 27, causal and i == 1`、`c`、`p (scores, weights)`、`p mixed`。停在加权求和完成后，能同时看到 0.7071、0.6698 和 10.679 的来历。用 `q` 退出。若权重接近 0.7311，先检查是否忘了除以 √2。

### 在 CPU 上复算

选做实验需要 PyTorch。可在已有 PyTorch 环境运行，或参考 [PyTorch 安装说明](https://pytorch.org/get-started/locally/) 选择适合本机的 CPU 版本。把下面代码保存为 `compare_attention.py`，执行 `python -B compare_attention.py`。本次验证使用 2.6.0 CPU 版，不下载模型。

```python
import torch
from torch.nn.functional import scaled_dot_product_attention
from labs.attention import attention

q = [[0, 0], [1, 0]]
k = [[1, 0], [0, 1]]
v = [12, 8]

def tensor(rows):
    return torch.tensor(rows, dtype=torch.float64)[None, None, :, :]

for mask in (False, True):
    result = scaled_dot_product_attention(
        tensor(q), tensor(k), tensor([[x] for x in v]),
        dropout_p=0.0, is_causal=mask)
    expected = [x for _, x in attention(q, k, v, mask)]
    actual = result.flatten().tolist()
    assert max(abs(a - b) for a, b in zip(actual, expected)) < 1e-10
    print(mask, [round(x, 4) for x in actual])
```

两个 None 在前面增加批次和头两个维度。Q、K 的形状是 [1, 1, 2, 2]，V 是 [1, 1, 2, 1]。为便于数值核对，使用双精度并把随机丢弃比例设成零。两行输出应为 False [10.0, 10.679] 和 True [12.0, 10.679]。误差阈值针对这组 CPU 双精度输入，不能原样套到低精度大模型上。

## 🔴 架构篇 · 上下文翻倍，哪些成本也跟着变化

若序列长度为 n，完整注意力每头有 n² 个位置对，每次点积计算 d 个分量。因果可见项有 n(n + 1) ÷ 2 个。以完整分数矩阵为例，长度 1024 时有 1,048,576 项，每项 2 字节约占 2 MiB。长度 2048 时约占 8 MiB。这只是单个头的一张假想完整矩阵，实际峰值还取决于批量、精度、实现和其他中间量。

生成时可以缓存已有位置的 K、V，减少重复计算，代价是随历史增长的缓存。输入很长时先判断哪些材料值得保留。优化前固定样本、遮罩与精度，比较输出误差、首个 token 延迟、后续生成速度和内存。若新内核让未来位置影响过去，先回退实现，复查掩码含义和维度顺序。

注意力权重只描述这一步的信息混合。权重高不能自动证明最终答案真实，也不能给工具授予执行权限。

## 自测、面试与交付

- **L1**　Q、K 和 V 各自负责什么？权重在哪一维归一化？
- **L2**　第一个位置的两个分数都是零，遮罩开关前后输出分别是多少？
- **L3**　让两个值都为 7，证明每行输出仍约为 7。
- **L4**　屏蔽未来的代码把未来分数设为零，为什么测试仍失败？
- **L5**　把上下文长度翻倍时，如何评估是否值得更换注意力实现？

[本章参考答案](../solutions/attention.md) · [实验源码](../labs/attention.py) · [自动测试](../tests/test_attention.py) · [课程地图](../project/CURRICULUM.md)
