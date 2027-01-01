# 13｜模型推理与接口，看到“共20页”就算生成完了吗？

> 两次请求都在屏幕上显示了“共20页”。第一次服务正常结束，第二次最后一条消息丢了。用户看到的字一模一样，系统应该打上同一个完成标记吗？

先读 [第 06 章](http_api.md)、[第 10 章](tokens.md) 和 [第 11 章](attention.md)。用 Python 3.10+ 回放一条被切成四块的模拟响应，检查汉字拆分、首次文字到达、长度截断和断流。时间来自样本，实验不加载语言模型。

## 🟢 基础篇 · 一条回复经过了哪些步骤

想象听写员边听边发简讯。收到一小段声音、听清第一个字、写完整句话、收到对方确认讲完，是四件不同的事。模型推理还多了一层切分，内部生成的 token、网络传输的字节块和读者看见的文字不一定同时到达。

| 术语 | 在哪里发生 | 作用 |
| --- | --- | --- |
| 推理 Inference | 模型运行时 | 用已有参数计算当前输入下的输出 |
| 预填充 Prefill | 处理提示词时 | 计算输入序列表示、准备可复用的键和值，并取得预测下一项所需的分数 |
| 解码 Decode | 逐步生成时 | 根据候选分数选出下一项，再用更新后的前缀继续预测 |
| 流式输出 Streaming | 接口与客户端之间 | 在整次生成结束前交出增量内容 |
| 结束原因 | 本轮输出收尾时 | 区分正常停止、触达长度上限等情况 |

### 把前两步在纸上跑一遍

假设已核实总页数是 20，给模型的任务是把结论改写成短句。为了练习，把候选片段简化成“共”“20”“页”和结束符。假设第一轮最高分是“共”，选中后把它放回前缀，再计算下一轮。第二轮最高分是“20”，第三轮是“页”，第四轮是结束符。这里的分数次序是手工设定的例子。模型可能会选错数字，正式报告仍应与原始计算结果核对。

推理服务可以把几步结果合并后再发。即使后台已经生成第一个 token，如果它还不能单独解码成完整字符，界面也可能暂时无字可显示。

## 🔵 原理篇 · 分清字节边界、消息边界和任务边界

本课用一个简化的逐行 JSON 协议，约定每条完整记录后面有一个换行符。它只接受两种对象，一种带 text 表示新文字，一种带 end 表示停止原因。这是为实验设计的格式。接入具体服务时要按其协议解析，不能把这套字段直接当成通用请求格式。

```text
{"text":"共"}
{"text":"20页"}
{"end":"stop"}
```

第一行在 UTF-8 下，“共”占三个字节。第一块数据只传来开头和“共”的第一个字节。如果收到一块就立即解码，就会遇到半个汉字。先保留字节，发现完整换行后才处理这一行。反过来，一块也可能装下三行，所以需要循环读取完整记录。

| 模拟到达时刻 | 本次收到什么 | 目前可以确定什么 |
| --- | --- | --- |
| 10 ms | 第一条记录的一部分 | 收到字节，尚不能显示文字 |
| 40 ms | 第一条记录的剩余部分 | 第一段完整文字“共”可用 |
| 70 ms | 第二条记录 | 已有“共20页”，仍在等待终止证据 |
| 90 ms | 结束记录 | stop，生成正常结束 |

从请求发起时刻 0 开始算，首批字节耗时 10 毫秒，首段可显示文字耗时 40 毫秒，完整响应耗时 90 毫秒。首次文字后又等了 50 毫秒。服务端首个 token 耗时通常称为 TTFT，测量前必须约定起点和观察位置。仅凭这里的客户端记录无法还原服务内部第一个 token 的生成时刻。

## 🟡 实践篇 · 先预测，再从仓库根目录运行

在终端逐行执行以下命令。第一条运行实验，第二条运行本章的自动测试。

```bash
python -B labs/stream.py
python -B -m unittest discover -s tests -p "test_stream.py" -v
```

程序输出如下，测试应以 `OK` 结束。

```text
('共20页', 40, 90, 'stop')
('共20页', 40, None, 'incomplete')
```

四个位置依次是收到的文字、第一段非空文字可用时刻、明确结束时刻和原因。第二次回放只去掉最后一块。None 表示没有收到终止记录，不等于耗时为零。

### 跟着行号读完整程序

对照 [实验文件](../labs/stream.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–8 行 · 准备两处缓冲与一个时钟

```python source
import json


def replay(chunks):
    pending = b""
    parts = []
    first = None
    previous = 0
```

- **1 行**　导入 JSON 解析器。
- **4–6 行**　pending 保存尚未凑齐一行的原始字节，parts 收集已经解析的文字片段。
- **7–8 行**　first 尚未确定时用 None，上一个时刻从请求发起时的 0 开始。

#### 第 9–18 行 · 先拼完整的一行再解码

```python source
    for ms, data in chunks:
        if type(ms) is not int or ms < previous:
            raise ValueError("time")
        previous = ms
        pending += data
        while b"\n" in pending:
            line, pending = pending.split(b"\n", 1)
            event = json.loads(line.decode("utf8"))
            if type(event) is not dict:
                raise ValueError("event")
```

- **9 行**　输入是按到达顺序排列的毫秒数与字节块。
- **10–12 行**　排除负数、倒退时钟和非整数，同一毫秒允许收到多块。
- **13–15 行**　把新数据接到剩余字节后面。只切第一个换行，右半边留给下一轮。while 允许一块中带多行。
- **16–18 行**　对完整行执行 UTF-8 解码，再解析 JSON，拒绝列表或其他非对象。

#### 第 19–27 行 · 把文字和结束记录分开

```python source
            if set(event) == {"text"} and type(event["text"]) is str:
                if event["text"] and first is None:
                    first = ms
                parts.append(event["text"])
            elif set(event) == {"end"} and event["end"] in ("stop", "length"):
                return "".join(parts), first, ms, event["end"]
            else:
                raise ValueError("event")
    return "".join(parts), first, None, "incomplete"
```

- **19 行**　只允许单个 text 字段，且值必须为字符串。
- **20–22 行**　第一次非空文字到达时记下时刻。用 is None 保证时刻 0 不会被误判。文字按出现顺序追加。
- **23–24 行**　收到指定结束原因后，拼接全文并返回。本例只处理一轮，终止记录后不再继续消费。
- **25–26 行**　遇到未知结构就报错，避免把错误提示拼进正文。
- **27 行**　输入自然耗尽仍未收到 end，就把部分文字标成 incomplete。

#### 第 30–34 行 · 人为选择一次不方便的切分

```python source
def sample():
    first = '{"text":"共"}\n'.encode("utf8")
    return [(10, first[:10]), (40, first[10:]),
            (70, '{"text":"20页"}\n'.encode("utf8")),
            (90, b'{"end":"stop"}\n')]
```

- **30–31 行**　先生成完整 UTF-8 字节串，再模拟运输过程。
- **32 行**　前十个字节里只有“共”的首字节，余下部分到第 40 毫秒才抵达。
- **33–34 行**　随后交付第二段正文与一个明确的停止原因。

#### 第 37–40 行 · 保留一份正常对照

```python source
if __name__ == "__main__":
    stream = sample()
    print(replay(stream))
    print(replay(stream[:-1]))
```

- **37–38 行**　准备同一份响应。
- **39 行**　直接回放全部数据。
- **40 行**　切片去掉末块，其他条件保持不变，比较状态差异。

### 项目练习 · 为同一请求换三种结尾

把下面的代码保存为 `request_demo.py`。从仓库根目录执行 `python -B request_demo.py`。将模拟服务限制为只接受一个固定问题，观察 stop、length 与断流三种结尾。

```python
import json
from labs.stream import replay, sample

def mock(request):
    if request["prompt"] != "合计多少页" or request["stream"] is not True:
        raise ValueError("unsupported request")
    return sample()

chunks = mock({"prompt": "合计多少页", "stream": True})
for reason in ("stop", "length", None):
    tail = [] if reason is None else [
        (90, (json.dumps({"end": reason}) + "\n").encode("utf8"))
    ]
    print(replay(chunks[:-1] + tail))
```

三行正文都相同。stop 表示本协议正常停止，length 表示碰到长度上限，应检查是否缺少后半句，incomplete 表示没有终止证据。把请求中的 stream 改成 False 会触发 unsupported request，提醒调用方当前只实现了流式分支。

## 🟠 进阶篇 · 真实服务怎样表达增量与结束原因

读 [llama.cpp 服务端生成聊天流结束块的第 603–635 行](https://github.com/ggml-org/llama.cpp/blob/2836c22f36f803f83b7bf6804f52f3d8ace96562/tools/server/server-task.cpp#L603-L635)。先按停止条件确定 length、stop 或 tool_calls。尚在输出内容的增量块里 finish_reason 为空，随后再构造携带停止原因的块。真实响应还包含 choices、delta、索引等内容。生成工具调用意味着下一步需要校验工具参数，不能据此宣告用户任务完成。

执行 `python -B -m pdb labs/stream.py`，输入 `b 13`、`c`、`p (ms, data)`。第一块末尾能看到单独的十六进制字节 `\xe5`。输入 `n`、`p pending`，再输入 `c`、`p (ms, pending)`，会发现第 40 毫秒追加新块之前，上次的半行仍在。用 `q` 退出。

测试文件的 test_boundaries 会把完整字节串从每个可能的位置切成两段。固定两段到达时间相同，就可以只比较分块位置对内容的影响。真实接收器还应限制未完成行的大小、累计输出与等待时间，并处理传输异常。本例缓存适用于小输入，反复拼接巨大字节串会产生额外复制。

## 🔴 架构篇 · 用首字、完成和业务核验三组信号排错

如果首字慢，先按相同请求号检查排队、模型加载、输入长度、预填充和网络缓冲。若首字快却一直不结束，要看后续生成速度、输出上限和终止消息。假设在同一服务端时钟上，第 1 个输出 token 在 0.4 秒产生，第 51 个在 2.4 秒产生，后续平均速度为 (51 − 1) ÷ (2.4 − 0.4) = 25 token/秒。不能拿客户端文字块的个数代替 token 数。

界面可以逐段显示临时内容，保存成品前再检查停止原因、格式和业务证据。若重试生成，要给不同尝试独立编号，避免把旧的半段和新回答直接拼接。若已经发出外部动作，先按 [第 18 章](history.md) 查账。适配新服务时用 [第 36 章](adapters.md) 的统一事件核对成功、截断与中断，再决定是否切换。

## 自测、面试与交付

- **L1**　第一批字节、第一段可见文字和最后一条记录有什么差别？
- **L2**　把末块从 90 毫秒推迟到 150 毫秒，其余不变。首段和完成时刻各是多少？
- **L3**　把四块合成一块，保持字节顺序不变，验证内容和原因。
- **L4**　文字已经齐全却显示 incomplete，先检查哪两处？
- **L5**　若上线后首字延迟降低但用户等待总时间增加，应如何定位？

[本章参考答案](../solutions/stream.md) · [实验源码](../labs/stream.py) · [自动测试](../tests/test_stream.py) · [课程地图](../project/CURRICULUM.md)
