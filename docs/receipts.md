# 38｜外部服务集成，保存超时后，哪一张回执能证明草稿已保存？

> 保存草稿的请求超时了。查账接口返回成功，正文写着“20”。为什么助手还不能在界面上打勾？

先读 [06 网络与 API](http_api.md)、[07 数据契约](contracts.md) 和 [18 长程状态](history.md)。这一次只写查询与验收路径，避免练习时重复创建草稿。 基础实验使用 Python 3.10+ 标准库和虚构数据。

## 🟢 基础篇 · 先看取件单上的号码

快递柜提示请求超时，包裹可能已经放进去。你会先查那一单的状态。隔壁柜子的成功短信、昨天的截图、只有半张的回执，都无法证明当前这份包裹放好了。实际服务还会有复制延迟，查到“没有”时，原写入也可能还在路上。

外部服务集成要把对方的格式翻译成本系统能依赖的事实。对账（Reconciliation）按原任务标识查证结果。清洗在这里指核对身份、状态、类型和有效期，然后只交出必要字段。字符串 "20" 和整数 20 看起来相同，契约却只接受整数。擅自转换可能掩盖上游版本变化。

| 结果 | 能说明什么 | 下一步 |
| --- | --- | --- |
| saved | 这条合格回执记录了页数 | 将页数交给业务核对 |
| absent | 该时刻查询未见记录 | 核查查询一致性与原请求状态 |
| stale | 回执太旧 | 重新读取权威来源 |
| invalid | 身份、格式或状态矛盾 | 隔离样本，核对协议 |
| unknown | 查询本身超时 | 保持待确认，稍后再查 |

## 🔵 原理篇 · 先定时间单位，再讨论过期

假设本机与服务端共用一个按秒计的时钟，允许回执年龄在 0 到 5 秒之间，含两端。年龄等于当前秒数减去回执生成秒数。第 95 秒生成，100 秒读取，年龄为 5。再过一秒，年龄为 6，同一张回执就失去证明力。来自未来的时间也要拦下。

```text
保存超时 → 用原任务号只读查询 → 查询超时 → unknown
                         └→ 得到响应 → 任务号与时间 → 状态和字段 → 标准结果
```

有三种操作容易混淆。查询只读取结果。重试是再次请求同一操作，需要确认允许重放并复用原操作标识。补偿是对已经生效的操作发起新的业务动作，例如按审批撤销多余预订。补偿也会失败，需要自己的回执。一次超时不足以决定执行后两者。

反例是把每个查询失败都翻译成 absent。原请求落库后，查询网络又断了。如果上层看到 absent 就新建第二份，最终会留下两个草稿。

## 🟡 实践篇 · 只让查询时钟走一秒

在含 README.md 的仓库根目录打开终端，逐行运行下面两条命令。如果看到 `>>>`，先输入 `exit()` 离开 Python 交互环境。

```bash
python -B labs/receipts.py
python -B -m unittest discover -s tests -p "test_receipts.py" -v
```

第一条命令的输出如下。第二条应运行 6 项测试，以 `OK` 结束。

```text
('saved', 20)
('stale', None)
```

两次读取的任务、状态、生成时刻和页数完全相同。第二行把数值替换为 None，避免后续步骤误用旧值。本例每次只查询一次。

### 跟着行号读完整程序

以下片段来自同一个[实验文件](../labs/receipts.py)。按原始行号对照阅读，运行时保留缩进并使用完整文件。

#### 第 1–8 行 · 核对查询对象和时间

```python source
def verify(raw, task, now):
    if type(raw) is not dict or raw.get("task") != task:
        return "invalid", None
    stamp = raw.get("at")
    if type(stamp) is not int or stamp > now:
        return "invalid", None
    if now - stamp > 5:
        return "stale", None
```

- **1–3 行**　先检查字典，再用 get 取任务号。调用者提供已核实的非空任务号。不同任务不能共用回执。
- **4–6 行**　at 是生成秒数，缺字段、类型不符或时间超前都返回 invalid。
- **7–8 行**　超过 5 秒先拒绝，不继续消费旧数据。

#### 第 9–18 行 · 分别解释存在和缺失

```python source
    if raw.get("state") == "absent":
        if "pages" in raw:
            return "invalid", None
        return "absent", None
    if raw.get("state") != "saved":
        return "invalid", None
    pages = raw.get("pages")
    if type(pages) is not int or pages < 1:
        return "invalid", None
    return "saved", pages
```

- **9–12 行**　明确的 absent 不能同时携带页数，即使 pages 的值为空也算契约冲突。
- **13–14 行**　其他未知状态不默认为成功。
- **15–17 行**　用严格类型检查排除布尔值。Python 中 True 在某些整数运算里会被当成 1。
- **18 行**　只返回规范状态和正整数，附带备注不会传下去。

#### 第 21–26 行 · 让超时保留不确定性

```python source
def reconcile(lookup, task, now):
    try:
        raw = lookup(task)
    except TimeoutError:
        return "unknown", None
    return verify(raw, task, now)
```

- **21–23 行**　lookup 是外部传入的查询函数。在实验中可以换成故意超时的函数。
- **24–25 行**　只处理约定的 TimeoutError，其他异常往上传，避免把程序错误误报为超时。
- **26 行**　查询返回后再让 verify 核验，本例用调用者提供的固定观察时刻。

#### 第 29–34 行 · 搭一个不会真的保存的服务

```python source
if __name__ == "__main__":
    def read(task):
        return {"task": task, "at": 95, "state": "saved", "pages": 20}

    for clock in (100, 101):
        print(reconcile(read, "draft7", clock))
```

- **29–31 行**　read 在本机生成固定响应。没有发送网络请求。
- **33–34 行**　clock 依次传入 100 和 101，打印的结果可以和手算年龄对照。

### 项目练习 · 只改页数字段的类型

在仓库根目录保存为 `try_receipts.py`，在终端运行 `python -B try_receipts.py`。先在纸上写出预测，再看断言是否通过。

```python
from labs.receipts import verify

for pages in (20, "20", True):
    raw = dict(task="d", state="saved", pages=pages, at=98)
    result = verify(raw, "d", 100)
    print(repr(pages), result)
    assert result == (("saved", 20) if type(pages) is int else ("invalid", None))
```

repr 会为字符串显示引号。三轮只有整数被接受。把 at 改为 94，会在检查页数之前得到 stale。先恢复 at 再查类型问题，避免把两个故障混在一起。

## 🟠 进阶篇 · 把网络客户端接到本地假服务

看 [HTTPX 0.28.1 的 MockTransport](https://github.com/encode/httpx/blob/26d48e0634e6ee9cdc0533996db289ce4b430177/httpx/_transports/mock.py#L19-L27)。同步入口先读请求，再交给自定义处理函数，最后核对响应对象类型。这样可以保留 HTTP 客户端的请求构造和 JSON 解析，同时绕开网络。若把异步处理函数误传给同步客户端，会走第 25–26 行的类型错误分支。

在终端运行 `python -B -m pdb labs/receipts.py`。看到 `(Pdb)` 后，依次输入 `b 7`、`c`、`p (task, now - stamp)`，分别设置断点、继续执行和查看现场。第一次停下应看到 `('draft7', 5)`。 再输入 `c`、`p now - stamp`，应看到 6。线上排查先核对任务号和时间单位，再查状态码、正文类型与数据源版本。 输入 `q` 退出调试。

选做实验。使用装有 `httpx==0.28.1` 的环境，把下段保存为 `mock_read.py`，执行 `python -B mock_read.py`。处理函数直接返回本地样本，第二条路径主动抛出读取超时。

```python
import httpx
from labs.receipts import reconcile

def handler(request):
    if request.url.path == "/slow":
        raise httpx.ReadTimeout("fixture", request=request)
    body = dict(task="d", at=99, state="saved", pages="20")
    return httpx.Response(200, json=body)

with httpx.Client(transport=httpx.MockTransport(handler), trust_env=False) as client:
    def read(task):
        try:
            return client.get("https://lesson.invalid/" + task).raise_for_status().json()
        except httpx.TimeoutException as exc:
            raise TimeoutError from exc

    print(reconcile(read, "d", 100))
    print(reconcile(read, "slow", 100))
```

先看到 `('invalid', None)`，再看到 `('unknown', None)`。HTTP 200 可以携带不合格正文。客户端的超时异常经过显式转换才会被 reconcile 捕获。实际接入还要分别处理 HTTP 错误、无效 JSON 和网络中断。

## 🔴 架构篇 · 让业务决定何时可以重新提交

接入层负责调用、解析、检查新鲜度和规范化。运行时保留原操作号与状态，业务层决定是否允许重试或补偿。生产中要绑定用户、租户、请求版本及内容摘要，并在收到回复后取可信当前时间。若只用请求发出时刻计算，慢查询会让旧回执看似新鲜。

假设每秒有 200 次保存，其中 2% 需要查账，每次最多查 3 次。按稳定流量估算，平均每秒最多新增 200 × 0.02 × 3 = 12 次查询。断网恢复时会集中到来，应分批安排并限制并发。

接入新版本先对同一批脱敏回执做双份解析，比较错误分布和错误放行次数。若新版接纳了矛盾回执，暂停自动确认并回到旧解析器。保留待查记录，不清空任务重新保存。

## 自测、面试与交付

- **L1**　查询超时和查无记录差在哪里？
- **L2**　回执时间是 95，观察时刻分别为 94、100、101，会怎样？
- **L3**　如何验证清洗不会泄漏附加字段？
- **L4**　为什么模拟的读取超时没有被捕获？
- **L5**　何时才考虑补偿？

[本章参考答案](../solutions/receipts.md) · [实验源码](../labs/receipts.py) · [自动测试](../tests/test_receipts.py) · [课程地图](../project/CURRICULUM.md)
