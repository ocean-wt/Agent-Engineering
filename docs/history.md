# 18｜长程状态，断线三天后，该继续还是重做？

> 周五，个人助手发起保存报告的请求，随即掉线。周一用户只说了“继续”。如果把最后一句指令再执行一遍，有可能多交一份报告。

先读 [第 06 章](http_api.md) 的两种断线和 [第 08 章](transactions.md) 的事务。用 Python 3.10+ 标准库，你会从一段 JSON 历史重建任务进度，并指出何时必须停下查账。实验只返回下一步建议，不向外部系统发请求。

## 🟢 基础篇 · 从接班本区分三种信息

接班本上写着“准备寄件”“等回单超时”。接班人应该先查寄件编号，不能因为没看到回单就认定没寄过。纸上记下一句话的时间和包裹真正发出的时间可能不同。程序崩溃时，这个差距决定恢复策略。

| 术语 | 回答的问题 | 样例 |
| --- | --- | --- |
| 事件 Event | 有什么事实已经记录下来 | intent 表示已登记一次尝试意图 |
| 状态 State | 读完历史，现在知道什么 | pending 表示已登记但尚无确定结果 |
| 动作 Action | 下一步可以做什么 | reconcile 表示向权威服务核对 |
| 重放 Replay | 清空内存后怎样找回进度 | 从第一条事件开始，按顺序重新计算 |
| 尝试预算 | 最多允许登记几次 | 本课总共两次，含第一次 |

一次任务可以跨越许多次模型调用和进程重启。模型上下文里可能只有一句“请继续”。运行时需要保留独立的业务记录，才能判断有哪些动作已经发生。这里假设每份日志只对应一个不可变的业务动作，顺序完整，事件由受信的执行端提供。

## 🔵 原理篇 · 从两个崩溃位置推出状态机

假设先写意图，再调用远端。机器可能在写意图后、发送前断电，也可能在远端成功、回执落盘前断电。两次重启都只看得到 intent。任何把 intent 固定解释为成功或失败的方案，至少会误判其中一次。

```text
ready   → intent        → pending
pending → ack 或 found  → done
pending → timeout       → unknown
unknown → found         → done
pending 或 unknown → absent → ready
```

ack 是直接收到的成功回执。found 是后来查账确认成功。absent 在这里有严格前提，服务能确认旧尝试没有生效且以后也不会生效。读副本时暂时查不到记录，不能生成这条事件。仍有疑问就保持待核对，不用猜测推进状态。

从 (ready, 0) 开始。收到 intent，计数变成 1。timeout 只增加一条历史，计数仍为 1。确认 absent 后回到 ready，剩余 2 − 1 = 1 次。再走一轮仍未成功，即使状态再次为 ready，预算也要求转人工。状态相同、计数不同，下一步就可能不同。

## 🟡 实践篇 · 先预测，再从仓库根目录运行

在终端逐行执行以下命令。第一条运行实验，第二条运行本章的自动测试。

```bash
python -B labs/history.py
python -B -m unittest discover -s tests -p "test_history.py" -v
```

程序输出如下，测试应以 `OK` 结束。

```text
('pending', 1, 'reconcile')
('unknown', 1, 'reconcile')
('ready', 1, 'send')
('pending', 2, 'reconcile')
('done', 2, 'stop')
```

三列分别是当前状态、已登记尝试数、恢复时建议的动作。每行都从新解码的历史开始。send 只是允许规划一次新尝试。真正发送前要先可靠记录新的 intent。

### 跟着行号读完整程序

对照 [实验文件](../labs/history.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–12 行 · 把允许的变化列成一张表

```python source
import json


TRANSITIONS = {
    ("ready", "intent"): "pending",
    ("pending", "ack"): "done",
    ("pending", "found"): "done",
    ("pending", "absent"): "ready",
    ("pending", "timeout"): "unknown",
    ("unknown", "found"): "done",
    ("unknown", "absent"): "ready",
}
```

- **1 行**　导入 JSON 模块，便于在文字和事件列表之间切换。
- **4–5 行**　用“原状态、事件”组成元组作为字典键，值是下一个状态。初始阶段只能接受意图。
- **6–9 行**　pending 可以收到直接回执、查账结果或等待超时。若重启时还没记录超时，也可直接查账。
- **10–12 行**　unknown 只接受两种确定结论。表里没有从 done 出发的路径。

#### 第 15–24 行 · 先判断能不能读这段历史

```python source
def replay(raw, limit=2):
    if type(limit) is not int or limit < 1:
        raise ValueError("limit")
    events = json.loads(raw)
    if not isinstance(events, list):
        raise ValueError("history")
    state, attempts = "ready", 0
    for seq, event in enumerate(events, 1):
        if not isinstance(event, str) or (state, event) not in TRANSITIONS:
            raise ValueError(f"invalid event {seq}")
```

- **15–17 行**　重放使用明确的尝试上限，拒绝布尔值、零和负数。
- **18–20 行**　从文本还原列表，避免把一个字符串误当一串事件。
- **21–22 行**　初始状态固定。enumerate 从 1 计数，使诊断编号与人阅读日志的顺序一致。
- **23–24 行**　检查事件类型和当前状态下的合法性，遇到第一条非法记录就暂停。

#### 第 25–36 行 · 重建事实，最后再选动作

```python source
        if event == "intent":
            if attempts == limit:
                raise ValueError("budget exceeded")
            attempts += 1
        state = TRANSITIONS[state, event]
    if state == "done":
        action = "stop"
    elif state in ("pending", "unknown"):
        action = "reconcile"
    else:
        action = "send" if attempts < limit else "review"
    return state, attempts, action
```

- **25–28 行**　只有 intent 消耗预算，历史本身越过上限也要报错。
- **29 行**　在表里查找下一个状态。循环内没有远端调用，重放一百次也不会发送一百封信。
- **30–33 行**　成功后停止，结果待定时只允许核对。
- **34–36 行**　回到 ready 后按剩余预算决定发起新尝试或转人工。返回三项证据。

#### 第 39–43 行 · 模拟五个不同的重启位置

```python source
if __name__ == "__main__":
    log = []
    for item in ("intent", "timeout", "absent", "intent", "ack"):
        log.append(item)
        print(replay(json.dumps(log)))
```

- **39–40 行**　从空日志开始。
- **41–42 行**　每次只追加一条事件。示例最后以直接回执成功结束。
- **43 行**　每追加一次就序列化、重放一次，观察中间状态。

### 项目练习 · 把周五的记录留给周一的程序

在根目录保存为 `resume_job.py`，执行 `python -B resume_job.py`。先运行一次，再结束程序重新运行，比较两次打印结果。示例只在专用目录首次创建记录。

```python
import json
from pathlib import Path
from labs.history import replay

file = Path(".local/history-lesson/weekend.json")
file.parent.mkdir(parents=True, exist_ok=True)
if not file.exists():
    file.write_text('["intent","timeout"]', encoding="utf8")
events = json.loads(file.read_text(encoding="utf8"))
for answer in ("found", "absent"):
    print(answer, replay(json.dumps(events + [answer])))
```

两种假设从同一条历史分叉。found 得到 done、1、stop，absent 得到 ready、1、send。把 limit 改为 1，再看第二种结果为何变成 review。查账答案是演示输入，示例文件不承诺并发写入或断电保护。

## 🟠 进阶篇 · 从第一条非法事件开始查

启动 `python -B -m pdb labs/history.py`，输入 `b 30`、`c`、`p (events, state, attempts)`。继续输入两次 `c`，再打印同一组变量。第三轮已经记录三条事件，尝试数却仍为 1。用 `q` 退出。若重启后预算重置，先看是否只保存了最后的 ready，漏掉之前的 intent。

打开 [Temporal Python SDK 的重放入口第 126–152 行](https://github.com/temporalio/sdk-python/blob/0d5b2307c06bba97aa0ddb9e1a42950ceca00062/temporalio/worker/_replayer.py#L126-L152)。它将历史交给异步迭代器，按配置决定遇到 replay_failure 时抛出异常还是返回包含结果的对象。这个入口没有把所有活动重新调用一遍。本章用显式转移表演示状态还原，未部署 Temporal，也没有实现它的工作流命令比对。

给函数传入 `'["intent","timeout","intent"]'`，应报 invalid event 3。排查时先检查旧尝试是否有确定结论，再核对历史是否缺行或换过规则版本。禁止为了通过测试直接补写一条虚构的 absent。

## 🔴 架构篇 · 日志很长时怎样缩短恢复时间

每次从头扫描 n 条事件需要做 n 次转移。若每 500 条保存一次检查点，当前共有 12,340 条，最新完整检查点在 12,000，只需再读 340 条。假定每条计算 0.1 毫秒，纯计算从 1234 毫秒降到 34 毫秒，未计读取和校验快照的开销。演示程序为教学反复扫描前缀，线上通常增量更新。

检查点至少带任务号、规则版本、已消费序号、状态和已用预算。事件先可靠持久化，再允许对应动作发生。工作进程重启后核对业务键、回执和当前权限。若两人同时接手，用 [第 33 章](leases.md) 的代次保护写入。新规则上线前用旧历史对照回放，若同一条历史产生了意外的新动作，停止派发并切回兼容读取器。

## 自测、面试与交付

- **L1**　为什么只有一条 intent 的历史还不能宣布成功？
- **L2**　总预算为两次，连续两轮 intent、timeout、absent 后会建议什么？
- **L3**　从同一份超时历史分别构造成功、未生效两种结论，验证动作不同。
- **L4**　日志第 3 条报错，前两条是 intent 和 timeout，应检查什么？
- **L5**　检查点只有 ready，没有计数器，会造成什么后果？

[本章参考答案](../solutions/history.md) · [实验源码](../labs/history.py) · [自动测试](../tests/test_history.py) · [课程地图](../project/CURRICULUM.md)
