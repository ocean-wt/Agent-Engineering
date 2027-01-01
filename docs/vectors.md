# 12｜向量与检索，为什么最长的向量没有排第一？

> 你要找和“报告页数”最相关的一份材料。A 的两个特征值是 [3, 4]，B 是 [1, 0]。按点积算，A 得 3 分、B 得 1 分。改用余弦相似度，B 却排第一。到底是哪条规则改变了？

先读 [第 11 章](attention.md) 的向量和点积。用 Python 3.10+ 写出一个精确检索器，再选做 FAISS 的索引对照。特征是人工设计的二维数字，不需要下载向量模型。

## 🟢 基础篇 · 从图书馆的两条分类轴开始

想象一个小型资料库。管理员在每份材料旁边写两个数，第一个表示页数统计相关特征的强度，第二个表示排版相关特征的强度。A 两项都有，B 只有页数特征，C 只有排版特征。现在问“谁的特征比例最像我想找的内容”，答案可能和“谁的页数特征最强”不同。

| 术语 | 在本课里的含义 | 例子 |
| --- | --- | --- |
| 向量 Vector | 按固定次序放置的一组数 | [3, 4] |
| 维度 Dimension | 每个向量里有多少个分量 | 页数、排版共两维 |
| 嵌入 Embedding | 把文本等输入映射到向量空间的表示 | 实际系统通常由模型生成 |
| 查询 Query | 用来寻找候选的向量 | [1, 0] 表示只关心第一轴 |
| 近邻 Nearest neighbors | 按指定度量与查询最接近的候选 | 要前两项时 k=2 |
| 索引 Index | 保存向量并提供检索操作的结构 | 下文用 FAISS 的平面索引验证 |

真实嵌入可能有数百或数千维，单独一维通常没有管理员手写的明确名称。两套模型即使都输出一样长的列表，也可能把不同含义放在不同方向。查询向量和资料向量必须使用兼容的表示与预处理。

## 🔵 原理篇 · 先确定长度有没有意义

把 [3, 4] 画成从原点向右 3 格、向上 4 格的箭头。勾股定理给出长度 √(3²+4²)=5。把每个分量除以 5，得到 [0.6, 0.8]，长度变成 1，方向不变。这一步叫 L2 归一化。写成公式，单位向量 u = x ÷ ‖x‖₂。

点积是对应分量相乘再求和。余弦相似度为两向量的点积除以各自长度的乘积，等价于先把两者都归一化再做点积。对非零向量，理论范围为 −1 到 1。相反方向得到 −1，互相垂直得到 0。

| 材料 | 原始向量 | 单位向量 | 与 [1,0] 的原始点积 | 余弦相似度 |
| --- | --- | --- | --- | --- |
| A | [3,4] | [0.6,0.8] | 3 | 0.6 |
| B | [1,0] | [1,0] | 1 | 1 |
| C | [0,2] | [0,1] | 0 | 0 |

B 的方向完全一致，所以余弦第一。把 A 扩大十倍，原始点积从 3 变成 30，余弦仍是 0.6。如果模型训练时把特征强度编码在长度里，随意归一化会丢信息。采用目标模型推荐的距离度量，并用带正确答案的查询验收。

### 为什么不能给零向量随手补个分数

[0, 0] 的长度为零，方向未定义，除法无法进行。直接给它 0 分，在全是负分的候选里它反而会胜出。这里让程序明确拒绝，调查是原文为空、特征丢失，还是编码器失败。也不能把维数不同的向量直接交给 zip，因为它会在较短的一边结束时静默停止。

## 🟡 实践篇 · 先预测，再从仓库根目录运行

在终端逐行执行以下命令。第一条运行实验，第二条运行本章的自动测试。

```bash
python -B labs/vectors.py
python -B -m unittest discover -s tests -p "test_vectors.py" -v
```

程序输出如下，测试应以 `OK` 结束。

```text
[('B', 1.0), ('A', 0.6), ('C', 0.0)]
[('C', 1.0), ('A', 0.8)]
```

第一轮取全部三项，第二轮改成只看排版轴并取前两项。要单独比较方向的影响，可以把两次 k 都设为 3。分数 0.8 描述当前表示里的方向关系，不是“有 80% 的概率正确”。

### 跟着行号读完整程序

对照 [实验文件](../labs/vectors.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–10 行 · 把箭头缩放到单位长度

```python source
from math import hypot, isfinite


def unit(vector):
    if not vector or any(type(x) not in (int, float) or not isfinite(x) for x in vector):
        raise ValueError("invalid vector")
    length = hypot(*vector)
    if not length or not isfinite(length):
        raise ValueError("invalid length")
    return [x / length for x in vector]
```

- **1 行**　hypot 计算欧氏长度，isfinite 排除无穷和非数。
- **4–6 行**　约定输入为普通数值列表，检查空序列、布尔值和非有限分量。
- **7 行**　星号把向量的分量逐个传给 hypot。例如 hypot(3, 4) 为 5。
- **8–9 行**　长度为 0 或不可表示时停止，避免用无效分数污染排序。
- **10 行**　列表推导对每一项做同一比例的缩放，保留原始输入。

#### 第 13–21 行 · 让每次比较使用同一套坐标

```python source
def search(query, documents, k=2):
    if type(k) is not int or k <= 0:
        raise ValueError("k")
    q = unit(query)
    scores = []
    for name, vector in documents.items():
        if len(vector) != len(q):
            raise ValueError("dimension")
        v = unit(vector)
```

- **13–15 行**　documents 是文档编号到向量的字典。只接受正整数 k。
- **16–17 行**　查询只需归一化一次，准备空列表保存分数。
- **18–20 行**　遍历文档，先核对数量再计算点积。
- **21 行**　每份材料也缩放到长度 1。后面会讨论如何避免对同一份材料反复计算。

#### 第 22–25 行 · 算分并选择前 k 个

```python source
        similarity = sum(a * b for a, b in zip(q, v))
        scores.append((name, similarity))
    scores.sort(key=lambda row: (-row[1], row[0]))
    return scores[:k]
```

- **22 行**　zip 按维度配对，先乘再把所有乘积相加。
- **23 行**　保留文档编号和分数，便于返回后找原文。
- **24 行**　排序函数生成一对排序键。负分数让高分排在前面，完全同分时按字符串编号升序。
- **25 行**　切片只取前 k 项。若材料不足，本函数只返回实际存在的项。

#### 第 28–31 行 · 换一个查询方向

```python source
if __name__ == "__main__":
    docs = {"A": [3, 4], "B": [1, 0], "C": [0, 2]}
    print(search([1, 0], docs, 3))
    print(search([0, 1], docs, 2))
```

- **28–29 行**　用三份固定材料排除语料变化。
- **30 行**　第一轴是页数，观察为什么 B 排在 A 前。
- **31 行**　查询旋转到第二轴，C 排到第一位，A 的相似度变为 0.8。

### 项目练习 · 把一份材料的特征放大十倍

在根目录保存为 `scale_query.py`，运行 `python -B scale_query.py`。先写下每次原始点积的第一名和余弦的第一名。

```python
from labs.vectors import search

for factor in (1, 10):
    docs = {"A": [3 * factor, 4 * factor], "B": [1, 0]}
    ranked = search([1, 0], docs)
    print(docs["A"][0], ranked)
    assert ranked == [("B", 1.0), ("A", 0.6)]
```

原始点积第一名一直是 A，分数从 3 变为 30。余弦两次都选 B。再把 factor 改成 0，程序应停止并提示 invalid length。不要以删除报错行的方式修复，先确认输入为什么没有任何有效特征。

## 🟠 进阶篇 · 用精确索引校验手算

打开 [FAISS 1.10.0 的 IndexFlat::search 第 26–42 行](https://github.com/facebookresearch/faiss/blob/189a9d4461233de798c2eb17fb6d354ceda542e6/faiss/IndexFlat.cpp#L26-L42)。入口先检查 k 为正，随后根据度量选择内积搜索或平方欧氏距离搜索。内积要大，距离要小。对两个单位向量，展开各维差值平方后得到 ‖u−v‖² = 2 − 2(u·v)。所以在归一化前提下，按平方距离升序与按内积降序可以得到相同顺序。

在终端执行 `python -B -m pdb labs/vectors.py`。依次输入 `b 24`、`b 25`、`c`、`p scores`，查看排序前的 A、B、C。再输入 `disable 1`、`c`、`p scores`，看到排序后的 B、A、C。禁用第一个断点能避免跟进同一行的 lambda 函数。用 `q` 退出。

### 选做实验 · 用 FAISS 复核两次查询

在兼容的独立 Python 环境中安装 `python -m pip install faiss-cpu==1.10.0 numpy==1.26.4`。本次在 Python 3.12 上验证。将下列程序保存为 `flat_check.py`，执行 `python -B flat_check.py`。

```python
import faiss
import numpy as np
from labs.vectors import search

docs = {"A": [3, 4], "B": [1, 0], "C": [0, 2]}
names = list(docs)
x = np.array(list(docs.values()), dtype="float32")
q = np.array([[1, 0], [0, 1]], dtype="float32")
faiss.normalize_L2(x)
faiss.normalize_L2(q)
index = faiss.IndexFlatIP(2)
index.add(x)
scores, ids = index.search(q, 3)
for row, query in enumerate(q.tolist()):
    expected = search(query, docs, 3)
    ranked = [names[j] for j in ids[row]]
    assert ranked == [key for key, _ in expected]
    assert np.allclose(scores[row], [s for _, s in expected], atol=1e-6, rtol=0)
    print(ranked)
```

x 的三行是三份资料，q 的两行是两次查询。normalize_L2 就地修改数组，IndexFlatIP(2) 接受二维向量。索引返回的是插入时的行号，必须通过 names 找回资料编号。应打印 B、A、C 和 C、A、B。单精度结果可能有微小误差，所以逐项允许百万分之一的绝对误差。样本没有同分，也没有要求库自动处理零向量。

## 🔴 架构篇 · 什么时候需要更换索引

设有 N 份资料，每个向量 d 维。逐一打分大约需要 N × d 次分量乘法，教学程序还会对全部 N 项排序。稳定资料可以在入库时归一化，查询端只处理新向量。若只要很少的 k，可以维护有限候选，减少完整排序的开销。

假设一百万个向量，每个 768 维，每维 4 字节。原始向量约占 3,072,000,000 字节，即 3.072 GB，约 2.86 GiB，尚未计入编号、索引结构和原文。若精确扫描太慢，可以评估近似近邻，代价是部分真正的近邻可能被漏掉。先保留精确检索做参照，记录同一批查询下前 k 个结果的重合比例、尾部延迟和内存。

在 PA 系统里，先限制允许访问的资料范围，并在取回原文时再次检查版本和权限。返回编号、来源和分数，然后交给 [第 19 章](assembly.md) 组装。更换向量模型时分开建索引，若关键材料召回下降，可以切回旧模型与旧索引的配套版本。

## 自测、面试与交付

- **L1**　点积和余弦相似度分别受长度怎样的影响？
- **L2**　查询 [0,1] 时三份材料的余弦排序和分数是什么？
- **L3**　写出两个方向相同、长度不同的向量，验证归一化结果相同。
- **L4**　为什么遇到零向量时不能简单把得分设成零？
- **L5**　要上线一个近似索引，你会用什么参照和指标判断是否值得？

[本章参考答案](../solutions/vectors.md) · [实验源码](../labs/vectors.py) · [自动测试](../tests/test_vectors.py) · [课程地图](../project/CURRICULUM.md)
