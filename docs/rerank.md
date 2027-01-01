# 21｜检索与重排，命中旧条款时，怎样证明引用仍然有效？

> 两套搜索系统都把“报告共 12 页”放在首位。今天刚好换版，新条款写着 20 页。要是只把第一条交给模型，它能从哪里知道多出来的 8 页？

先读 [12 向量与检索](vectors.md) 和 [19 上下文组装](assembly.md)。本章接收两份预先排好的榜单，亲手实现融合与重排。 基础实验使用 Python 3.10+ 标准库和虚构数据。

## 🟢 基础篇 · 图书馆的两种找法

照书名找，能命中特定编号。按内容找，输入“有多厚”也可能找到“页数”。前者靠词项匹配，后者可以用向量表示语义。把两路候选合在一起叫混合检索。图书管理员也许记得昨天换了新版，排序器只有读到有效期字段才能做相同判断。

把一整本规定塞进模型既费位置又难以定位。切块是把原文分成能独立引用的段落。比如“第 10 日起，报告上限为 20 页”要连同标题、日期、编号保留。若把日期单独切掉，数字虽然正确，适用时间却无从判断。本课用四个字段表示块的内容，完整原文留在源文档。

| 环节 | 回答的问题 | 本例产物 |
| --- | --- | --- |
| 召回 | 哪些段落值得看 | 两份编号榜单 |
| 融合 | 不同量纲的榜单怎样合并 | 每个编号一个综合分 |
| 重排 | 哪些候选适用于这次问题 | 当前有效的报告排在前面 |
| 引用 | 回答里的数字出自哪一版 | A2 和 20 一起返回 |

检索增强生成（Retrieval-Augmented Generation，RAG）还要把证据送入生成环节并核对答案。先把证据链单独做对。本例没有调用生成模型。

## 🔵 原理篇 · 从两份名次算出一个会过期的第一名

关键词榜是 A1、B1、A2，语义榜是 A1、A2。两边的原始分数可能一个是几十，一个小于 1，直接相加会偏向数值大的那边。倒数排名融合（Reciprocal Rank Fusion，RRF）只使用名次。按本章固定的实现，从位置 0 开始，每路贡献 1 / (2 + 位置)，缺席贡献 0。常数 2 是本次选定的配置，换实现前先核对起点和常数。

| 块 | 关键词贡献 | 语义贡献 | 总分 | 第 10 日 |
| --- | --- | --- | --- | --- |
| A1 | 1/2 | 1/2 | 1 | 已到失效日 |
| A2 | 1/4 | 1/3 | 7/12 | 今天生效 |
| B1 | 1/3 | 0 | 1/3 | 属于发票 |

```text
两份榜单 → 按编号累计 → 只取前 K 项 → 有效报告置顶 → 唯一时引用
                                      └→ 没有或存在冲突时留空
```

先截断再重排有一个硬限制。K=1 时看不见 A2，任何下游重排都救不回来。若标准答案只有 A2 这一块，召回率等于候选中命中的标准块数除以标准块总数。K 从 1 变成 2，召回率从 0/1 变成 1/1。这里的分数只表达名次支持度，不能解释为正确概率。

## 🟡 实践篇 · 只改候选数量，观察引用如何变化

在含 README.md 的仓库根目录打开终端，逐行运行下面两条命令。如果看到 `>>>`，先输入 `exit()` 离开 Python 交互环境。

```bash
python -B labs/rerank.py
python -B -m unittest discover -s tests -p "test_rerank.py" -v
```

第一条命令的输出如下。第二条应运行 6 项测试，以 `OK` 结束。

```text
(['A1'], None)
(['A2', 'A1'], ('A2', 20))
(['A2', 'A1', 'B1'], ('A2', 20))
```

每行左边是重排过的编号，右边是实际可交给生成器的引用。None 表示缺证据或有冲突。第三行多了一张发票，引用仍指向报告。

### 跟着行号读完整程序

以下片段来自同一个[实验文件](../labs/rerank.py)。按原始行号对照阅读，运行时保留缩进并使用完整文件。

#### 第 1–6 行 · 把原文变成可核对的块

```python source
CHUNKS = {
    "A1": ("report", 0, 10, 12),
    "A2": ("report", 10, 30, 20),
    "B1": ("invoice", 0, 30, 8),
}
RANKS = (["A1", "B1", "A2"], ["A1", "A2"])
```

- **1–5 行**　字典的键是稳定编号。值依次存主题、生效日、失效日、页数。区间包含开始日，排除结束日。
- **6 行**　两个列表保留各路先后顺序。它们是固定输入，未运行搜索服务。

#### 第 9–16 行 · 避免同一路给自己重复投票

```python source
def fuse(rankings):
    scores = {}
    for ranking in rankings:
        if len(set(ranking)) != len(ranking):
            raise ValueError("duplicate")
        for pos, ref in enumerate(ranking):
            scores[ref] = scores.get(ref, 0) + 1 / (2 + pos)
    return sorted(scores, key=scores.get, reverse=True), scores
```

- **9–11 行**　scores 按编号累加，外层每轮处理一份榜单。
- **12–13 行**　set 去重后长度变小表示同一榜重复，先报错，跨榜重复则有意义。
- **14–15 行**　enumerate 同时给出从零开始的位置和编号。get 在第一次出现时返回默认值 0。
- **16 行**　sorted 按取出的总分从大到小排列。相同分数沿用首次出现顺序。

#### 第 19–23 行 · 设置候选池大小

```python source
def cite(day, limit, rankings=RANKS):
    if type(limit) is not int or limit < 1:
        raise ValueError("limit")
    order, scores = fuse(rankings)
    candidates = order[:limit]
```

- **19–21 行**　默认使用示例榜单。禁止负数和零，避免负切片悄悄改变语义。
- **22–23 行**　保留融合分供调试。切片 [:limit] 至多取 limit 个编号。

#### 第 25–35 行 · 用日期和主题重排

```python source
    def eligible(ref):
        topic, start, end, pages = CHUNKS[ref]
        return topic == "report" and start <= day < end

    ranked = sorted(candidates, key=eligible, reverse=True)
    if not ranked or not eligible(ranked[0]):
        return ranked, None
    if len(ranked) > 1 and eligible(ranked[1]):
        return ranked, None
    best = ranked[0]
    return ranked, (best, CHUNKS[best][3])
```

- **25–27 行**　内层函数能读到外层的 day。取出四项，要求主题和有效期同时满足。
- **29 行**　布尔值 True 排在 False 之前，组内保持融合顺序。
- **30–33 行**　空列表先短路。首项不合格或第二项也合格时拒绝猜测。只能检查入围的冲突。
- **34–35 行**　取唯一合格编号和下标 3 的页数，避免只交出孤立数字。

#### 第 38–40 行 · 控制变量

```python source
if __name__ == "__main__":
    for size in (1, 2, 3):
        print(cite(10, size))
```

- **38–40 行**　直接运行时固定第 10 日，依次放行一、二、三条候选。导入函数时不会打印。

### 项目练习 · 让同一份证据跨过午夜

在仓库根目录保存为 `try_rerank.py`，在终端运行 `python -B try_rerank.py`。先在纸上写出预测，再看断言是否通过。

```python
from labs.rerank import cite

for day, expected in [(9, ("A1", 12)), (10, ("A2", 20)), (30, None)]:
    order, source = cite(day, 2)
    print(day, order, source)
    assert source == expected
```

第 9 日可引 A1，第 10 日要引 A2，第 30 日两份都过期。把候选数改为 1，第二个断言就会失败。恢复为 2 后再改变日期，便能区分漏召回与过期。

## 🟠 进阶篇 · 从排名累加追到截断

跟读 [Qdrant Client 1.13.3 的融合函数](https://github.com/qdrant/qdrant-client/blob/eaee466fca445acff9b54e555b4fce3ef2a0f108/qdrant_client/hybrid/fusion.py#L4-L29)。第 7–11 行设置常数，第 15–21 行遍历结果并按点编号累加，第 23–28 行排序、截断、回填分数。试想把 A2 从第二份榜单拿掉，它只剩 1/4，会掉到 B1 后面。上游函数处理名次，本课额外检查有效期和同榜重复。

在终端运行 `python -B -m pdb labs/rerank.py`。看到 `(Pdb)` 后，依次输入 `b 29`、`c`、`p (day, candidates)`，分别设置断点、继续执行和查看现场。第一次停下应看到 `(10, ['A1'])`。 先确认 A2 是否在 candidates，再看日期和主题。如果清单里压根没有 A2，应回到召回或截断环节。 输入 `q` 退出调试。

选做对照。使用装有 `qdrant-client==1.13.3` 的独立 Python 环境，把以下内容保存为 `compare_rank.py` 后运行 `python -B compare_rank.py`。用整数映射编号，无需启动数据库。

```python
from qdrant_client.models import ScoredPoint
from qdrant_client.hybrid.fusion import reciprocal_rank_fusion
from labs.rerank import RANKS, fuse

order, scores = fuse(RANKS)
rows = [[ScoredPoint(id=order.index(ref), version=1, score=0.0)
         for ref in rank] for rank in RANKS]
points = reciprocal_rank_fusion(rows)
assert [order[p.id] for p in points] == order
assert all(abs(p.score - scores[order[p.id]]) < 1e-9 for p in points)
print([round(p.score, 4) for p in points])
```

应得到 `[1.0, 0.5833, 0.3333]`。对照同时检查编号与未舍入的分数。这里只调用客户端融合函数。

## 🔴 架构篇 · 先过滤权限，再权衡检索深度

权限条件应在检索时生效，不能指望最后删掉不该看到的段落。若权威库支持按日期过滤，可以先筛有效版本，减少旧文抢占名额。还要由源库保证版本区间不重叠。若无法保证，应查齐该条款所有当前版本再决定是否引用。

假设每个候选单独重排花 3 毫秒，串行看 10 个要 30 毫秒，看 50 个要 150 毫秒。批量模型需要重新实测。用相同问题比较有效证据召回率、引用正确率和时延。若新算法分数更高却增加过期引用，恢复旧排序和索引版本，保留日期检查，回放切换日前后样本。

## 自测、面试与交付

- **L1**　为什么切块时要带上生效日期？
- **L2**　去掉语义榜的 A2 后，K=2 能引到新版吗？
- **L3**　怎样只改变一个参数救回引用？
- **L4**　A2 已入围仍返回空，查什么？
- **L5**　如何防止两个有效版本中只有一个入围？

[本章参考答案](../solutions/rerank.md) · [实验源码](../labs/rerank.py) · [自动测试](../tests/test_rerank.py) · [课程地图](../project/CURRICULUM.md)
