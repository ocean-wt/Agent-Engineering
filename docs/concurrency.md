# 05｜并发基础

报告助手需要三份互不依赖的资料。A 等 300 毫秒，B 等 100 毫秒，C 等 200 毫秒。小林要求报告按 A、B、C 排版，等到一半还可能点击停止。你会让谁先开始？在什么时刻才敢告诉他“已停止”？

先修第 02 章的列表、字典和异常处理。使用 Python 3.12 标准库，计时器模拟等待，不访问网络。完成后你能画出执行时间线，用事件证明三次读取发生重叠，并验证停止后资源得到清理。

## 🟢 基础篇 · 一个人能同时等三杯茶吗

把热水倒进第一只杯子，等茶叶泡开，再碰第二只杯子，这是串行。依次注水后分别按时取出茶包，这个人仍只有一双手，却可以同时等三杯茶。能重叠的是浸泡时间。若每杯都得不停搅拌，只有一双手就会遇到新的瓶颈。

把茶杯换成三个读取请求。发请求和处理响应需要 CPU，等待响应期间 CPU 可以去处理别的事情。多个任务在同一段时间内都有进展叫**并发**。两个核心在同一时刻分别执行计算叫**并行**。读者要的排序约束落在排版这一步，因此可以先发出三个请求，再按原顺序组装。

| 术语 | 在程序里承担什么职责 | 怎么认出来 |
| --- | --- | --- |
| 协程 | 保存可以暂停和继续的执行过程 | 调用 `async def` 函数得到协程对象 |
| 任务 Task | 驱动协程，记录运行、完成或取消 | `create_task` 返回可等待的任务 |
| 事件循环 | 安排就绪任务继续执行，等候计时器或 I/O | 本章用 `asyncio.run` 管理一次循环的生命周期 |
| 等待点 | 等结果，未就绪时有机会交出控制权 | `await` 后面跟可等待对象 |

只写 `read("A", .3, [])` 会得到一个尚未运行的协程。直接 `await read(...)` 会等它返回才能继续下一行。要让三次读取重叠，先把三项都交给调度器。

## 🔵 原理篇 · 先算必须等多久

假设三份资料从零时刻可读，等待时间固定，有三个可用连接，忽略创建任务、解析和排版时间。串行的结束时间是 300 + 100 + 200 = 600 毫秒。并发时，缺任何一份都不能交稿，所以最早交稿时间至少是三者最大值 300 毫秒。三项同时开始时恰好能达到这个下界，理想加速比为 600 ÷ 300 = 2。

| 时间（毫秒） | 串行方案 | 并发方案 |
| --- | --- | --- |
| 0 | 开始 A | 依次启动 A、B、C |
| 100 | 等 A | B 返回，存入第 2 个位置 |
| 200 | 等 A | C 返回，存入第 3 个位置 |
| 300 | A 返回，启动 B | A 补齐第 1 个位置，可以排版 |
| 400 | B 返回，启动 C | 已交稿 |
| 600 | C 返回，可以排版 | 已交稿 |

事件循环在一个线程里一次运行一个任务。A 执行到需要等待的计时器时挂起，B 才有机会执行。计时器到期后，循环把相应工作安排到就绪队列里，前面的工作处理完才能继续。已完成的对象可能让 `await` 直接返回。因此看见这个关键字还不足以证明任务发生了切换。

**推翻一个假设。** 如果 C 的地址要从 A 的结果里解析，A → C 这条依赖链至少需要 500 毫秒。此时 B 可以和 A 一起开始。即使再买十个连接，也不能提前知道 C 的地址。第 15 章会把这种约束画成任务图。

## 🟡 实践篇 · 分别打印排版顺序和完成顺序

从仓库根目录运行，先遮住后两行输出，预测第二列和最后的四个事件。

```bash
python -B labs/concurrency.py
python -B -m unittest discover -s tests -p "test_concurrency.py" -v
```

一次本地实测如下。第一列是交给报告的结果，第二列只保留完成事件，第三列是本次测到的秒数。

```text
['A', 'B', 'C'] ['A', 'B', 'C'] 0.631
['A', 'B', 'C'] ['B', 'C', 'A'] 0.3
[('start', 'A'), ('cancel', 'A'), ('cleanup', 'A'), ('joined', 'A')]
```

计时器精度、其他进程和系统负载都会影响读数。不要把 0.300 秒或 B 最先回来写成接口承诺。程序用 `cleanup` 记录走到了清理位置，实际打开文件时仍需在此处关闭它。

### 跟着行号读完整程序

对照 [实验文件](../labs/concurrency.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–2 行 · 引入调度与计时

```python source
import asyncio
from time import perf_counter
```

- **1 行**　导入标准库事件循环和任务接口。
- **2 行**　用差值测量经过的时间，保留等待消耗的时间。

#### 第 5–15 行 · 给一次读取留下证据

```python source
async def read(name, delay, trace):
    trace.append(("start", name))
    try:
        await asyncio.sleep(delay)
        trace.append(("done", name))
        return name
    except asyncio.CancelledError:
        trace.append(("cancel", name))
        raise
    finally:
        trace.append(("cleanup", name))
```

- **5–6 行**　每项收到名字、等待秒数和同一份事件列表。记录开始说明协程已经获得执行机会。
- **7–8 行**　把可能被取消的等待放进保护范围，交出控制权。
- **9–10 行**　正常返回前登记完成。用名字充当资料，方便跟踪结果位置。
- **11–13 行**　在取消路径记录收到请求，再用裸 `raise` 继续向外传递原异常，避免把取消当作成功。
- **14–15 行**　正常返回和取消都会经过 `finally`。测试要数每个名字的清理次数。

#### 第 18–28 行 · 只改变发起读取的方式

```python source
async def run(delays, parallel=True):
    trace = []
    start = perf_counter()
    if parallel:
        results = await asyncio.gather(
            *(read(k, v, trace) for k, v in delays.items()))
    else:
        results = []
        for k, v in delays.items():
            results.append(await read(k, v, trace))
    return results, trace, perf_counter() - start
```

- **18–20 行**　每轮新建事件列表，记录起点。参数 `parallel` 在这里选择协程并发模式，整个实验只用一个事件循环线程。
- **21–23 行**　按字典插入顺序生成协程。星号把它们展开为独立参数。`gather` 调度它们，成功时按传参顺序交回列表。
- **24–27 行**　对照组在循环内部等待单项结果。A 未返回时，还没有开始 B。
- **28 行**　返回结果、轨迹和耗时，三者分别回答排版、执行和性能问题。

#### 第 31–40 行 · 等到子任务确实退出

```python source
async def cancel_one():
    trace = []
    task = asyncio.create_task(read("A", 60, trace))
    await asyncio.sleep(0)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        trace.append(("joined", "A"))
    return trace
```

- **31–33 行**　创建一个原本要等 60 秒的读取，留下能取消它的句柄。
- **34 行**　主动让出一次运行机会。在本例的默认调度条件下，A 得以进入等待。生产代码可用 `asyncio.Event` 显式通知已就绪。
- **35 行**　发出取消请求，此时不能宣称清理已完成。
- **36–39 行**　等待子任务退出，看到它传播的取消异常才登记 `joined`。这里的调用者主动取消了自己创建的孩子。
- **40 行**　把证据交给外层测试。

#### 第 43–47 行 · 解读打印结果

```python source
if __name__ == "__main__":
    for parallel in (False, True):
        names, events, seconds = asyncio.run(run({"A": .3, "B": .1, "C": .2}, parallel))
        print(names, [k for event, k in events if event == "done"], round(seconds, 3))
    print(asyncio.run(cancel_one()))
```

- **43 行**　导入模块时跳过演示，便于测试复用函数。
- **44–45 行**　同一组输入分别执行串行和并发，计时区间在 `run` 内部。
- **46 行**　从轨迹筛出 `done`，与返回列表并排比较。只对显示的秒数取整到三位小数。
- **47 行**　单独运行停止实验，查看清理和确认的先后关系。

### 项目练习 · 在三次读取之间放一把放大镜

在仓库根目录保存为 `observe.py`，执行 `python -B observe.py`。把等待都改为零，看看还能不能从轨迹分辨两种方案。

```python
import asyncio
from labs.concurrency import run

for mode in (False, True):
    names, trace, _ = asyncio.run(run(dict.fromkeys("ABC", 0), mode))
    first_done = next(i for i, row in enumerate(trace) if row[0] == "done")
    started = [key for op, key in trace[:first_done] if op == "start"]
    print(mode, names, started)
    assert len(started) == (3 if mode else 1)
```

默认调度下，串行首次完成前只有 A 开始，并发时三项都已开始。零延迟的 `asyncio.sleep(0)` 仍主动让出控制权。把它换成一个马上返回的普通计算，三项同时处在等待中的证据就会消失。

## 🟠 进阶篇 · 为什么加了 async 还是卡住

在实验文件的副本中，将第 8 行替换成 `time.sleep(delay)` 并在顶部加入 `import time`。只运行前两组计时，跳过第 47 行，以免阻塞一分钟。若看到 A 清理以后 B 才开始，先确认有没有同步调用占住事件循环。恢复原行，再运行单元测试。真实的同步读文件可考虑 `await asyncio.to_thread(...)`，同时核实底层库支持线程并发，取消外层等待也不会强制结束已启动的线程。

沿着 [CPython 3.12.7 的 sleep 实现](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Lib/asyncio/tasks.py#L653-L667) 读两条路径。非正延迟交给 `__sleep0`。正延迟创建一个代表未来结果的 Future，`call_later` 安排到点填入结果，协程等待这个 Future，最后在 `finally` 中取消计时器句柄。回到项目练习，就能解释零延迟仍有切换的原因。

接着读 [gather 的顺序和取消约定](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Lib/asyncio/tasks.py#L731-L755)。默认情况下一个孩子抛出异常，等待者可立即收到异常，其他孩子仍可能继续运行。取消一个尚未完成的 `gather` 会把取消传给尚未完成的孩子。排错时要区分谁先失败、谁发起取消，以及事件循环退出时发生了什么。

## 🔴 架构篇 · 选择执行方式，定义停止的含义

先问瓶颈在哪里。大量能主动挂起的网络读取适合异步客户端。只有同步接口、主要在等 I/O 时可用有上限的线程池。常规开启 GIL 的 CPython 下，持续执行纯 Python 计算可以考虑进程池，同时测量序列化和进程启动成本。对三条小记录，传输成本可能超过计算本身。

若供应商只允许两个并发请求，就按两条通道重算。先发 A、B，100 毫秒时让 C 接替 B，约 300 毫秒结束。若先发 B、C，再让 A 接替 B，则约需 400 毫秒。限制并发数之后，发起次序开始影响交稿时间。第 16 章会让你比较平均等待和最后完工时间。

在个人助手里把“已请求停止”和“已停止”分开。收到停止后先停止派发，通知仍在执行的任务，等待清理并记录结果。若三份资料必须同时成功，可用 Python 3.11 起提供的 `TaskGroup` 组织它们，让普通子任务异常触发同组其余任务取消，退出上下文时等它们收尾。若允许部分缺失，逐项标明失败，禁止用零页掩盖缺失。远端写操作可能已经生效，状态未知时需用业务回执核对，再决定是否重试。

## 自测、面试与交付

- **L1**　用泡茶解释并发和并行，并指出排版顺序由谁保证。
- **L2**　三份独立资料分别等待 4、2、3 秒。三条通道和两条通道按原序启动，各多久完成？
- **L3**　把输入顺序改为 C、A、B，证明结果顺序保持一致，且每项清理一次。
- **L4**　调用 cancel 后界面马上显示已停止，随后又有文件写入。应检查哪几件事？
- **L5**　三份资料缺一不可，其中一份读取失败，如何设计同组收尾和交稿条件？

[本章参考答案](../solutions/concurrency.md) · [实验源码](../labs/concurrency.py) · [自动测试](../tests/test_concurrency.py) · [课程地图](../project/CURRICULUM.md)
