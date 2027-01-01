# 36｜模型适配器，换了模型，为什么界面少显示了最后两个字？

> 模拟模型把“20”和完成信号放在同一条消息里。本地服务先发“20”，再发一条空的结束消息。有人看到完成就退出，结果一种实现正常，另一种丢掉了正文。

先读 [第 13 章](stream.md) 与 [第 35 章](registry.md)。用 Python 3.10+ 标准库把两种输入格式转为同一套事件。样本是本地构造的字典，选取 Ollama generate 的部分字段，不需要下载模型或启动服务。

## 🟢 基础篇 · 给两个不同的窗口配一位翻译

用户希望看见输入中的文字逐步出现，最后知道是完成、被截断还是遇到错误。界面没有必要了解每个提供方把文字藏在哪个字段里。适配器负责把外部格式翻译成系统能识别的事件，同时保留会影响后续决策的差异。

| 术语 | 例子 | 谁使用 |
| --- | --- | --- |
| 提供方 Provider | 教学模拟源 mock、本地 Ollama 服务 | 路由层选择获准的目标 |
| 帧 Frame | 本课指已解码的一条字典记录 | 适配器读取 |
| 增量 delta | 本次新产生的一段文字 | 前台追加展示 |
| 结束 end | 原始停止原因，如 stop、length | 运行框架决定是否需要续写或核验 |
| 错误 error | 提供方报错、字段错误或缺少终止消息 | 调度与观测系统分类处理 |

对远端云接口、本机模型服务、企业私有部署，通常要分别管理地址、认证、模型名和数据边界。它们完全可能采用相同协议。同样的 JSON 形状也不能证明它们有同样的隐私保护。

## 🔵 原理篇 · 让三种不同的结局保持可区分

本课只处理一条纯文本回复，收到第一条终止记录就结束。先写出调用方要求，再决定翻译顺序。

```text
mock     {text="20", done=True, done_reason="stop"}
ollama   {response="20", done=False} → {response="", done=True, done_reason="stop"}
统一后    delta("20") → end("stop")
```

若先判断 done 再提取文字，mock 会漏掉 20。如果把“没有下一帧”解释成正常完成，Ollama 第二帧丢失后又会误报成功。所以每帧按错误、字段类型、非空文字、结束状态的顺序处理。收到空文字不意味着生成结束。

| 观察到的证据 | 应输出什么 | 可否直接宣布任务成功 |
| --- | --- | --- |
| done 为真，原因 stop | end、stop | 仍需检查业务内容 |
| done 为真，原因 length | end、length | 可能被长度上限截断 |
| done 为真，没给原因 | end、unspecified | 原因未知，按业务要求核对 |
| 输入耗尽但一直没看见 done | error、incomplete | 保留部分文本并标记未完成 |

统一接口还要讲清增量与累计文本的区别。假设两帧是“2”和“20”，在增量协议里拼接为“220”，在累计协议里最终是“20”。不能凭某两条消息的样子猜测协议。

## 🟡 实践篇 · 先预测，再从仓库根目录运行

在终端逐行执行以下命令。第一条运行实验，第二条运行本章的自动测试。

```bash
python -B labs/adapters.py
python -B -m unittest discover -s tests -p "test_adapters.py" -v
```

程序输出如下，测试应以 `OK` 结束。

```text
[('delta', '20'), ('end', 'stop')]
[('delta', '20'), ('end', 'stop')]
[('delta', '20'), ('error', 'incomplete')]
```

前两行输入帧数不同，业务事件相同。第三行只省略了 Ollama 的结束帧，已经显示的文字可以暂留，任务状态却要变成未完成。

### 跟着行号读完整程序

对照 [实验文件](../labs/adapters.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–7 行 · 定义界面真正需要的事件

```python source
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    kind: str
    value: str
```

- **1 行**　导入 dataclass。
- **4–7 行**　冻结的 Event 存放类别和值。delta 的值是新增文本，end 的值是原因，error 的值是诊断信息。

#### 第 10–19 行 · 先处理未知格式和明确错误

```python source
def adapt(provider, frames):
    if provider not in ("mock", "ollama"):
        raise ValueError("unknown provider")
    for frame in frames:
        if type(frame) is not dict:
            yield Event("error", "bad frame")
            return
        if "error" in frame:
            yield Event("error", str(frame["error"]))
            return
```

- **10–12 行**　adapt 是生成器，只有消费它时才开始执行。未知提供方是调用配置错误，直接报告。
- **13–16 行**　逐条读取已经解码的帧。yield 先交出一个事件，调用者再次取值时继续运行，return 结束迭代。
- **17–19 行**　若提供方明确报错，保留错误内容并停止。真实接入在展示前还要脱敏。

#### 第 20–27 行 · 找到正文，先交出最后一段

```python source
        field = "text" if provider == "mock" else "response"
        text = frame.get(field)
        done = frame.get("done")
        if type(text) is not str or type(done) is not bool:
            yield Event("error", "bad frame")
            return
        if text:
            yield Event("delta", text)
```

- **20 行**　根据已知协议选择字段，不能把另一个提供方的同名字段当作兜底。
- **21–25 行**　正文必须是字符串，done 必须是真正的布尔值。文字 "false" 在 Python 条件中会被当作真值，因此要严格检查。
- **26–27 行**　只发非空增量，即使同一帧含有结束信号也先保留本段文字。

#### 第 28–35 行 · 区分明确结束与流中断

```python source
        if done:
            reason = frame.get("done_reason", "unspecified")
            if type(reason) is not str or not reason:
                yield Event("error", "bad reason")
                return
            yield Event("end", reason)
            return
    yield Event("error", "incomplete")
```

- **28–29 行**　只有 done 为真才读结束原因。缺失时使用专门的未知标记。
- **30–32 行**　原因字段存在但类型不对或为空，明确报告格式错误。
- **33–34 行**　发出唯一的结束事件并停止。
- **35 行**　若循环自然耗尽，说明没有等到结束帧，报告 incomplete。

#### 第 38–43 行 · 固定内容，只改变帧结构

```python source
if __name__ == "__main__":
    demo = [{"text": "20", "done": True, "done_reason": "stop"}]
    local = [{"response": "20", "done": False},
             {"response": "", "done": True, "done_reason": "stop"}]
    for name, frames in (("mock", demo), ("ollama", local), ("ollama", local[:1])):
        print([(e.kind, e.value) for e in adapt(name, frames)])
```

- **38–39 行**　模拟源把文字和停止原因放在同一帧。
- **40–41 行**　本地服务样本多出一帧，最后的 response 为空。
- **42–43 行**　第三次用切片去掉终止帧，打印每次实际交出的类别与值。

### 项目练习 · 把同一段话分成两次发出

保存为 `compare_events.py`，运行 `python -B compare_events.py`。把最后一个数字和长度上限放在同一帧，看能否保留这两项证据。

```python
from labs.adapters import adapt

frames = [
    {"response": "2", "done": False},
    {"response": "0", "done": True, "done_reason": "length"},
]
events = list(adapt("ollama", frames))
text = "".join(e.value for e in events if e.kind == "delta")
print(text, events[-1])
assert text == "20"
assert (events[-1].kind, events[-1].value) == ("end", "length")
```

结果应同时含有 20 和 length。再把最后一帧改成 `{"error": "busy"}`。此时只会得到“2”和一个错误，原来的成功断言应该失败。不要仅把 length 改写成 stop 来通过测试。

## 🟠 进阶篇 · 沿 Ollama 原始类型定位字段

查看 [Ollama v0.6.5 的 GenerateResponse 第 440–461 行](https://github.com/ollama/ollama/blob/0f3f9e353df96d4cfc40ac19114c782a57fe30f5/api/types.go#L440-L461)。Response 是输出文本，Done 是完成标志，DoneReason 带有 omitempty，因此调用者可能看不到该键。再读 [ChatResponse 第 190–208 行](https://github.com/ollama/ollama/blob/0f3f9e353df96d4cfc40ac19114c782a57fe30f5/api/types.go#L190-L208)，聊天接口把结果放在 Message 中，统计信息另有字段。若把聊天帧发给本课的 generate 适配器，正确行为是拒绝错误形状。

执行 `python -B -m pdb labs/adapters.py`，输入 `b 26`、`c`、`p (provider, text, done)`。第一次应是 mock、20、True。再输入 `c` 和相同的打印命令，第二次为 ollama、20、False。文字相同，结束标志不同。使用 `q` 退出。

若输出重复，先确认上游返回增量还是累计值，再核对调用重试时是否重放了旧帧。若界面卡在“生成中”，先查看是否已经收到 done，再追踪生成器是否被完整消费。真实网络超时应由传输层转换成明确失败事件，本课只演示输入耗尽与样本报错。

## 🔴 架构篇 · 对齐语义，还要保留差异

把一套模型接入拆成四层。配置决定模型和端点，传输层处理连接、取消和字节流，适配器解析协议字段，运行框架记录轨迹并决定下一步。工具调用、图片、推理内容和用量统计若未实现，应该显式说明支持范围。自由文本不能自动升级成工具指令。

假设每次生成 100 段各 10 个字符的内容。增量传输共 1000 个字符，若每次都发累计文本则需 10 × (1 + 2 + … + 100) = 50,500 个字符。这里没有计入编码和协议头，不能当作网络字节数。输出较长时要控制缓冲、展示刷新频率和阻塞队列。

上线前使用同一组成功、截断、中断、畸形与错误样本对照两版适配器。保留原始错误类别与请求编号，诊断信息按需脱敏。新版本误报完成时回滚解析逻辑，保留已经发生的外部动作记录。私有端点不可用时是否允许改走云端，必须由单独的路由和授权规则决定。

## 自测、面试与交付

- **L1**　为什么发现 done=True 还不能立刻 return？
- **L2**　两帧分别为“2”和“20”，增量与累计协议的最终文本分别是什么？
- **L3**　让模拟源和 Ollama 样本都返回“25”，核对事件序列。
- **L4**　已经看到了答案但没有结束帧，该记录什么证据？
- **L5**　如何为新提供方设计一组接入检查？

[本章参考答案](../solutions/adapters.md) · [实验源码](../labs/adapters.py) · [自动测试](../tests/test_adapters.py) · [课程地图](../project/CURRICULUM.md)
