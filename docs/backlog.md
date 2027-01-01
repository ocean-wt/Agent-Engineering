# 04｜数据结构与算法，怎样让重复的请求只排一次队

> 前台依次收到 A、B、A、C。第一份 A 又恰好失败了一次。直接把每张单都交给助手，A 可能被做两遍。看到 A 就永远丢弃，下次重试又没有机会。该留下哪一张？

先读 [第 02 章](records.md)的集合与列表。实验使用 Python 3.10+ 标准库，全部在内存中运行。我们只处理一批已经收齐的请求，编号代表同一份不变的工作。

## 🟢 基础篇 · 排队次序与是否出现过是两个问题

取四张卡片，写上 A、B、A、C。桌上放一个从左向右的队列，旁边放一张登记表。收到卡片时先看登记表。名字已有就记一次重复，否则把卡放到队尾并登记。现在队列是 A、B、C。

轮到执行时只从队头拿。A 第一次失败，把它排到尾部，不能把所有人堵在门口。B 和 C 先完成，然后重试 A。再准备一张完工表，只有做成的工作才在上面打勾。

| 物件 | 程序中的结构 | 最常做的动作 |
| --- | --- | --- |
| 等待的卡片 | 双端队列 deque | 右边追加、左边取出 |
| 等候登记表 | 集合 queued | 判断一个编号是否已排队 |
| 完工表 | 集合 done | 查看哪些编号已成功 |
| 流水账 | 列表 trace | 按发生顺序保留每次决定 |

**数据结构**指的是数据怎样组织，**算法**指完成任务要按什么步骤操作这些数据。只用集合，难以表达先后次序。只用队列，确认末尾是否有 A 可能要从开头一路找过去。两者结合要多用一点内存，也多了一项维护责任，即同一动作不能只更新一边。

## 🔵 原理篇 · 先写出每一步结束时都必须成立的条件

用队列保存顺序，用集合保存其中出现过的不同编号。如果队里绝不会同时有两份 A，那么每次入队、出队、重试处理结束后，应该同时满足下面两个关系。

```text
set(pending) == queued
len(pending) == len(queued)
```

第一条检查名字是否一致，第二条排除队里偷偷多出重复项。例如 pending 是 A、A、B，queued 是 A、B。第一条通过，第二条失败。这样的稳定条件叫**不变量**。它可以帮助你把排错范围缩到第一次打破条件的那一步。

| 操作结束 | pending 从左到右 | queued | done |
| --- | --- | --- | --- |
| 收到全部卡片 | A B C | A B C | 空 |
| A 失败并排到尾部 | B C A | A B C | 空 |
| B 成功 | C A | A C | B |
| C 成功 | A | A | B C |
| A 成功 | 空 | 空 | A B C |

集合列为了阅读方便按字母排，程序不依赖集合的遍历顺序。done 每项只出现一次，不能单独证明每份工作只被执行一次。要查 A 尝试过几次，需要回头看 trace。

### 一次查找和一批查找相差多少

假设编号都不相同。每来一张都从头扫描列表。第一张要比较 0 次，第二张 1 次，第 n 张 n−1 次。把首尾相加，得到总比较次数 `n(n−1)/2`。当 n=1000 时是 499500 次。用集合做成员查询，通常平均每次所需工作近似常数，1000 张卡需要 1000 次成员查询。一次集合查询内部也有计算与比较，这两个数字不能直接换算为加速倍数。

设本批共有 u 个不同编号，其中 f 个各失败一次。每次成功从队中永久移除一个编号，临时失败只会额外增加一次尝试。因此总尝试数是 u+f，不超过 2u。若失败时忘了消耗掉故障标记，同一项就可能一直绕圈。

## 🟡 实践篇 · 逐条核对队列是怎样变化的

在仓库根目录逐行运行。

```bash
python -B labs/backlog.py
python -B -m unittest discover -s tests -p test_backlog.py -v
```

```text
[('duplicate', 'A'), ('retry', 'A'), ('done', 'B'), ('done', 'C'), ('done', 'A')]
['A', 'B', 'C']
```

第一个 duplicate 说明收件时跳过了第二份 A。retry 说明第一次真正执行 A 失败。后面的三个 done 才是完成顺序。最后一行只是为方便比较而排序的成功集合，绝不能据此判断 A 第一个成功。

现在单独改变一项条件，运行 `python -B -c "from labs.backlog import dispatch; print(dispatch(['A','B','A','C'])[1])"`。第二次不再注入失败，应该仍有一次重复，但成功顺序恢复成 A、B、C。

再试 `python -B -c "from labs.backlog import dispatch; print(dispatch(['A','']))"`。空编号会报 invalid key。本程序先检查整批再执行，故不会在错误之前交付一部分已经做完的工作。

### 跟着行号读完整程序

对照 [实验文件](../labs/backlog.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–8 行 · 给四类事实分别留位置

```python source
from collections import deque


def dispatch(requests, fail_once=()):
    pending = deque()
    queued, done = set(), set()
    failures = set(fail_once)
    trace = []
```

- **1 行**　从标准库导入 deque，读作双端队列。两端都能高效加入和移除。
- **4 行**　requests 是收到的编号。fail_once 默认是空元组，表示不故意制造失败。
- **5–6 行**　pending 记录顺序。queued 和 done 分别是新建的两个集合，彼此不共用内容。
- **7–8 行**　把故障列表复制成集合，便于消耗一次性标记。trace 是只追加决定的列表。

#### 第 9–16 行 · 先收齐本批请求

```python source
    for key in requests:
        if not isinstance(key, str) or not key.strip():
            raise ValueError("invalid key")
        if key in queued:
            trace.append(("duplicate", key))
            continue
        pending.append(key)
        queued.add(key)
```

- **9–11 行**　逐个读取编号。先检查字符串类型，再用 strip 排除只含空白的编号。实际键保持原样，A 和带空格的 A 仍然不同。
- **12–14 行**　发现已经在队里，写一条 duplicate。continue 直接进入下一轮，跳过后面的两次写入。
- **15–16 行**　右侧追加并登记。只写队列会漏掉重复检查，只写集合则可能让任务消失。

#### 第 17–24 行 · 给临时失败一次重试机会

```python source
    while pending:
        key = pending.popleft()
        queued.remove(key)
        if key in failures:
            failures.remove(key)
            pending.append(key)
            queued.add(key)
            trace.append(("retry", key))
```

- **17–19 行**　只要队列非空就取出最左边的编号。remove 同时在登记表中移除它，如果本来不存在会报错，便于发现不一致。
- **20–21 行**　当前编号需要失败一次时，先移除失败标记。再次出队时就能进入成功分支。
- **22–24 行**　重新排到右端，恢复在队登记并记录重试。这里没有向成功集合写入。

#### 第 25–34 行 · 成功以后留下什么

```python source
        else:
            done.add(key)
            trace.append(("done", key))
    return done, trace


if __name__ == "__main__":
    completed, log = dispatch(["A", "B", "A", "C"], fail_once=["A"])
    print(log)
    print(sorted(completed))
```

- **25–27 行**　未触发故障就登记完成，同时保留带顺序的事件。
- **28 行**　直到队列为空才返回成功集合和流水账。
- **31–32 行**　直接执行时提供四次请求与一个临时故障。
- **33–34 行**　先打印原始决定顺序，再对成功集合排序打印。sorted 返回新列表，不会改变 trace。

### 项目练习 · 给队列加一份核对报告

创建 `my_backlog.py`，运行 `python -B my_backlog.py`。先写下三个预期数字，再看程序输出。

```python
from labs.backlog import dispatch

done, log = dispatch(["A", "B", "A", "C"], ["A"])
attempts = [key for event, key in log if event in ("done", "retry")]
success = [key for event, key in log if event == "done"]
assert len(success) == len(set(success)) == len(done)
print(len(attempts), len(success), attempts.count("A"))
```

结果是 4、3、2。A 尝试了两次，只完成一次。再把失败清单换成 A、B、C，应该得到 6、3、2。若把 duplicate 也当成执行尝试，第一项会多 1。监控报表里把“收到几条”“尝试几次”“成功几份”分开，可以避免把网络重发当成算力开销。

本实验的去重范围是一次 dispatch 调用。再次调用会新建集合。若同一个任务明天又被送来，程序不会自动认出昨天的完成结果。长期记录可对照 [第 31 章](recovery.md)。

## 🟠 进阶篇 · 为什么从左边拿一张卡不用搬动后面所有人

阅读 [CPython 3.12.7 的 deque_popleft 第 259–291 行](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Modules/_collectionsmodule.c#L259-L291)。第 264–267 行先拒绝空队列。第 269–272 行通过左端索引读取对象，然后移动索引、减少长度。第 274 行后处理块边界，有剩余内容时切换到相邻块，空队列时可把索引重置到中部。

这解释了为什么这里优先选择 deque。等价地用列表 pop(0)，剩余元素的引用通常要向前挪一位。若一直从队尾取，虽然列表也很方便，却成了后进先出，最后来的插到了前面。结构选择首先得符合业务顺序。

在 `python -B -m pdb labs/backlog.py` 输入 `b 20`、`c`、`p list(pending)`、`p queued`、`p failures`。刚拿出 A 时，队里只剩 B、C。输入 `b 24`、`c`，A 已回到队尾，失败集合为空。此处输入 `p set(pending) == queued` 验证不变量。不要在调试器里调用 popleft 观察队头，改用 `p pending[0]`。

## 🔴 架构篇 · 一个进程内的去重，什么时候开始不够用

如果开始边收边办，任务从 queued 移除到写入 done 之间还有“正在执行”这段时间。此时来了第二份 A，仅检查 queued 就会把它重新放进队列。需要把等待、执行中、已完成分开，或用一条记录配状态字段表达，并把检查与状态改变放进同一次原子操作。

当队列从一台机器扩展到多台，两个进程各自的集合互相不可见。把去重约束放到共享的业务记录上，键至少包含所属范围、任务号和必要的输入版本。已经完成的键是否保留一天还是一周，要根据消息可能重投的最长窗口和隐私期限决定。

假设每秒收到 100 个全新编号，一天就有 864 万个。若每条逻辑记录按 100 字节估算，裸数据约 864 MB，未计数据库索引、运行时对象和副本。不能无限积累内存集合。替换旧队列前，先对相同输入做只读回放，比较重复提交和漏任务。切换异常时保留待处理清单与已完成记录，先停派再核对。

## 自测、面试与交付

- **L1**　为什么既有队列又有集合？
- **L2**　依次收到 B、B、A，B 失败一次，写出事件顺序。
- **L3**　统计本批有多少请求没有进入执行阶段。
- **L4**　面试追问，为什么最后的成功集合无法证明没人被重复执行？
- **L5**　如果请求在执行中再次到达，应该增加什么状态？

[本章参考答案](../solutions/backlog.md) · [实验源码](../labs/backlog.py) · [自动测试](../tests/test_backlog.py) · [课程地图](../project/CURRICULUM.md)
