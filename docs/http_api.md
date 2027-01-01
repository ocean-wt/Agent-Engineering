# 06｜网络与 API，断线时草稿究竟保存了吗？

> 点击保存，加载圈转了几秒，最后只剩“连接已断开”。再点一次是补救，还是重复创建？

先理解 [第 05 章](concurrency.md) 的等待和取消。本章用 Python 3.10+ 标准库在本机启动一次性 HTTP 服务。无需互联网、账号或密钥，系统需允许程序监听本机回环地址。你会亲眼看到完全相同的客户端错误对应两种不同结果。

## 🟢 基础篇 · 沿着一条请求走到服务端

把保存草稿想成去窗口交表。你递出申请，工作人员登记，然后给你回执。窗口突然关闭时，你手上缺的是回执。对方有没有登记，单看你空着的手无法判断。网络还会把数据分成许多小段传输，所以应用需要明确规定一条完整请求长什么样。

| 术语 | 要解决的问题 | 实验里的位置 |
| --- | --- | --- |
| IP 地址 | 把数据送往哪个网络地址 | 127.0.0.1 是本机回环地址 |
| 端口 | 在这台机器上找哪个服务入口 | 绑定 0 让系统分配可用端口 |
| TCP | 连接正常时按顺序交付字节流，处理传输丢失 | 传送请求和响应，无法证明业务提交 |
| HTTP | 规定方法、路径、消息头和响应状态等 | POST /draft，成功返回 201 |
| API | 约定程序可以请求什么、要交什么、怎样解释返回 | 此处只约定保存一份固定的虚构草稿 |

浏览器打开站点时常用 GET 读取资源。这里用 POST 提交创建请求。请求行告诉服务要做什么，Host 等请求头提供附加信息，需要传资料时还会带正文。本练习省略正文，服务端直接登记 T。201 表示服务报告资源已创建。404 通常表示找不到目标，500 表示服务内部错误。收到错误响应与完全收不到响应，能用来排查的证据不同。

### WebSocket 和 RPC 放在哪里

HTTP 请求与响应很适合一次保存。若要持续推送长任务进度，WebSocket 可以让双方在一条持续连接上互发消息。重连后仍要靠事件序号查缺补漏。RPC 把远程请求包装成类似 `save_draft(T)` 的方法调用，可以借助 HTTP 等传输机制实现。即使调用形式像本地函数，等待超时后仍要处理结果未知。

## 🔵 原理篇 · 找出客户端无法区分的两条路径

把一次保存拆成四个事件。客户端发出请求，服务端接收，服务端登记，客户端读到回执。让连接分别在登记前和登记后中断。

```text
路径甲  发出 → 接收 → 断开                       客户端没有状态行
路径乙  发出 → 接收 → 登记 T → 断开              客户端没有状态行
路径丙  发出 → 接收 → 登记 T → 发送并收到 201     客户端明确成功
```

甲乙的观测值相同，登记数分别为 0 和 1。只接受“连接已断开”这一条输入的判断函数，没法同时答对两次。解决问题需要增加信息，比如按任务号查询服务端的权威记录。

超时描述的是等待上限。假设在客户端开始等响应后的第 50 毫秒完成登记，第 300 毫秒才会发回状态行，而读取上限为 200 毫秒，调用者会先停止等待。把上限改为 500 毫秒也只能覆盖这组假设，不能消除断线。下面的实验用事件控制等待顺序，避免依赖恰好卡在某个毫秒。

## 🟡 实践篇 · 先预测，再从仓库根目录运行

在终端逐行执行以下命令。第一条运行实验，第二条运行本章的自动测试。

```bash
python -B labs/http_api.py
python -B -m unittest discover -s tests -p "test_http_api.py" -v
```

程序输出如下，测试应以 `OK` 结束。

```text
normal (201, 1)
before ('closed', 0)
after ('closed', 1)
delay ('timeout', 1)
```

括号内左边是客户端观测，右边是测试者在服务线程结束后清点的记录数。客户端在真实网络中看不到这个列表。这里的“保存”特指追加到内存，持久化将在 [第 08 章](transactions.md) 验证。

### 跟着行号读完整程序

对照 [实验文件](../labs/http_api.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–3 行 · 找到两端和同步信号

```python source
from http.client import HTTPConnection, RemoteDisconnected
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Event, Thread
```

- **1 行**　HTTPConnection 负责客户端收发，RemoteDisconnected 表示响应开始前对端关闭。
- **2 行**　导入服务和每次请求使用的处理类。
- **3 行**　Thread 让服务与客户端同时推进，Event 用来通知等待中的服务可以收尾。

#### 第 6–12 行 · 为每轮创建独立记录

```python source
def experiment(mode):
    saved = []
    release = Event()

    class Draft(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
```

- **6–8 行**　mode 是实验控制量。每一轮初始化新列表和一个尚未触发的事件。
- **10–12 行**　在函数内部定义处理类，让它能使用本轮的变量。覆盖日志函数以保持输出简短。

#### 第 14–24 行 · 把断点放在登记动作两侧

```python source
        def do_POST(self):
            if mode == "before":
                return
            saved.append("T")
            if mode == "after":
                return
            if mode == "delay":
                release.wait(5)
                return
            self.send_response(201)
            self.end_headers()
```

- **14 行**　标准库根据 POST 方法调用这个处理函数。本例只有一个客户端和一个约定路径，处理器没有实现路径路由。
- **15–16 行**　before 直接结束，没有发送响应。
- **17 行**　把 T 加入列表，模拟一次业务生效。
- **18–19 行**　after 在生效后离开，仍没有状态行。
- **20–22 行**　delay 等客户端给出信号，最多等待 5 秒，然后结束。
- **23–24 行**　正常路径先准备 201，再结束响应头并发出。

#### 第 26–35 行 · 在同一台电脑上收发

```python source
    with HTTPServer(("127.0.0.1", 0), Draft) as server:
        server.timeout = 5
        thread = Thread(target=server.handle_request)
        thread.start()
        client = HTTPConnection(*server.server_address, timeout=2)
        try:
            client.request("POST", "/draft")
            if mode == "delay":
                client.sock.settimeout(0.2)
            seen = client.getresponse().status
```

- **26–27 行**　只监听回环地址，系统选端口。5 秒是服务等待接入的上限。
- **28–29 行**　传入函数本身让新线程处理一次请求。若在这里先调用它，主线程就无法及时发出请求。
- **30 行**　星号展开服务器实际地址和端口。一般连接操作设置 2 秒超时。
- **31–32 行**　发出 POST 请求，尚未取得返回状态。
- **33–34 行**　只给 delay 场景缩短后续套接字等待上限，0.2 秒等于 200 毫秒。
- **35 行**　等待响应，读到后提取状态码。

#### 第 36–44 行 · 分别记录断开与超时

```python source
        except RemoteDisconnected:
            seen = "closed"
        except TimeoutError:
            seen = "timeout"
        finally:
            client.close()
            release.set()
            thread.join()
    return seen, len(saved)
```

- **36–39 行**　只捕获这两类预期异常，其他错误保留现场。
- **40–43 行**　无论走哪条路径都关闭客户端、唤醒等待者并等服务线程结束。顺序反过来会白等。
- **44 行**　两边结束后才清点记录，避免读取尚未稳定的状态。

#### 第 47–49 行 · 做四次独立对照

```python source
if __name__ == "__main__":
    for case in ("normal", "before", "after", "delay"):
        print(case, experiment(case))
```

- **47–48 行**　直接运行文件时依次切换四个控制量。
- **49 行**　每轮只输出场景、观测和计数。

### 项目练习 · 证明一个错误提示不够用

在仓库根目录保存为 `lost_reply.py`，执行 `python -B lost_reply.py`。假设界面只能读到下标 0，能不能区分这两个任务？

```python
from labs.http_api import experiment

a = experiment("before")
b = experiment("after")
print(a[0], b[0])
print(a[1], b[1])
assert a[0] == b[0]
assert a[1] != b[1]
```

第一行两个 closed，第二行却是 0 和 1。把 after 改成 before，第二个断言就会失败，说明实验必须把故障放在生效动作两侧。若提示无法绑定地址，先核实本机是否允许回环监听，仍受限时可先使用网页模拟。

## 🟠 进阶篇 · 客户端在哪里判定连接已断开

跟读 [CPython 3.12.7 的 HTTPResponse 第 291–307 行](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Lib/http/client.py#L291-L307)。先尝试读第一行，检查长度。若读到空串，在拆解协议版本和状态之前就抛出 RemoteDisconnected。这里没有查询服务端保存状态的步骤。读到有内容却格式错误的行会走另外的解析分支。

运行 `python -B -m pdb labs/http_api.py`，输入 `b 44`、`c`、`p (mode, seen, saved)`。再两次交替输入 `c` 和相同的打印命令，观察 before、after 的记录差异。输入 `q` 退出。在第 44 行暂停时两个线程已完成，避免人为停顿改变网络时序。

如果经常超时，先分别记录排队、建立连接、服务处理和读取响应的耗时。单次套接字超时并非整个业务的总截止时间。多个阶段和多轮重试会叠加，盲目延长等待还会占住更多并发位置。

## 🔴 架构篇 · 为没有回执的写操作设计一条路

客户端先保存稳定的业务编号，服务端用它识别同一动作。接到重复请求时，相同编号和内容复用回执，内容不同就报告冲突。断连后先按编号查账。明确成功就展示结果，尚在运行就等待，查不到也要考虑写入仍在路上。只有服务保证同键防重且预算允许，才用原编号重试。无法核实的操作转人工处理。

假设每秒 10 次请求，平均等待从 0.2 秒升至 2 秒，稳态下平均在途请求约从 2 个升至 20 个。这里用的是到达率乘平均停留时间，前提是系统稳定且平均值有代表性。若无条件重发，实际到达率还会升高。上线时限制尝试次数并保留查账通道，异常时关闭自动重试。

本课的 http.server 只用于本机教学。正式接入还要处理身份、传输保护、访问范围和请求大小。持续进度和最终回执分别记录，界面显示“正在核对”比凭断线直接宣布失败更准确。

## 自测、面试与交付

- **L1**　IP、端口、HTTP 路径分别定位什么？
- **L2**　服务在 50 毫秒登记，300 毫秒返回，读取上限为 200 毫秒，双方各看到什么？
- **L3**　写出一个能证明断线后已登记的断言。
- **L4**　抓到 closed 后有人想立刻重新创建一份草稿，缺了哪条证据？
- **L5**　怎样让长任务在进度连接断开后仍可安全恢复？

[本章参考答案](../solutions/http_api.md) · [实验源码](../labs/http_api.py) · [自动测试](../tests/test_http_api.py) · [课程地图](../project/CURRICULUM.md)
