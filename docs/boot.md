# 51｜虚拟机与 MicroVM，虚拟机启动了，为什么还不能接任务？

> 用户点下“生成报告”，平台说虚拟机已启动，助手却还打不开预览工具。究竟该从什么时候开始计时，又该在哪一刻停止？

先读 [第 09 章](layers.md) 的内核边界与 [第 15 章](planning.md) 的依赖关系。用 Python 3.10+ 标准库计算一条冷启动时间线。下文所有毫秒数都是便于手算的假设，实验没有创建虚拟机，也没有测量 Firecracker 性能。

## 🟢 基础篇 · 把一台机器拆成几件事

租一间办公室，拿到钥匙时电脑可能还没联网，办公软件也没装好。如果用户要的是一份能打开的预览，计时就应该持续到助手能使用工具。真实启动过程还有资源争用和依赖关系，不能靠一张“已经开门”的照片判断。

| 术语 | 在系统里做什么 | 能证明什么 |
| --- | --- | --- |
| 宿主机 Host | 提供物理 CPU、内存和设备 | 资源从哪里来 |
| VMM | 虚拟机监控器，管理虚拟硬件与运行生命周期 | 已创建运行环境 |
| vCPU | 来宾看到的虚拟处理器 | 可以调度来宾执行指令 |
| 来宾 Guest | 在虚拟硬件上运行自己的内核和应用 | 来宾启动进度 |
| 就绪探测 Probe | 检查指定服务能否执行最小操作 | 这一项能力此刻是否可用 |

普通 Linux 容器的进程共同使用所在 Linux 主机的内核。虚拟机里运行独立的来宾内核，通过虚拟硬件与宿主机协作。MicroVM 仍然属于虚拟机。它常通过精简设备模型和启动路径来降低开销。以 Firecracker 为例，用户态 VMM 借助 Linux KVM 提供硬件虚拟化。来宾拥有自己的内核，底层物理资源和宿主软件仍然是共享依赖。

## 🔵 原理篇 · 从用户的截止时间倒推关键路径

假定排队后，平台可以分别准备磁盘和网络资源。等两者齐备，创建虚拟机、启动来宾、检查工具按顺序完成。这里的磁盘和网络准备指平台在外部安排的资源，不能推断某个 VMM 内部恰好按这张图并行执行。

```text
                     ┌ 磁盘 80 ms ┐
排队 30 ms → 获准分配 ┤            ├→ VMM 40 ms → 来宾 60 ms → 探测 20 ms
                     └ 网络 50 ms ┘
```

串行需要 30 + 80 + 50 + 40 + 60 + 20 = 280 毫秒。若两项准备互不争资源且能同时开始，汇合点只等较慢的一项，并行总时长为 30 + max(80, 50) + 40 + 60 + 20 = 230 毫秒。两种方案总工作量相同，用户少等了 50 毫秒。

| 并行方案的里程碑 | 时刻 | 还缺什么 |
| --- | --- | --- |
| 网络资源就绪 | 80 ms | 磁盘再等 30 ms |
| VMM 准备完毕 | 150 ms | 来宾与应用 |
| 来宾启动完毕 | 210 ms | 最小功能探测 |
| 探测通过 | 230 ms | 再核对截止时间与派发资格 |

若期限从用户提交开始算 250 毫秒，串行晚 30 毫秒，并行剩 20 毫秒。缩短网络时间到 10 毫秒会有帮助吗？磁盘仍需 80 毫秒，汇合时刻没动。决定最早完成时刻的依赖链称为关键路径。

## 🟡 实践篇 · 先预测，再从仓库根目录运行

在终端逐行执行以下命令。第一条运行实验，第二条运行本章的自动测试。

```bash
python -B labs/boot.py
python -B -m unittest discover -s tests -p "test_boot.py" -v
```

程序输出如下，测试应以 `OK` 结束。

```text
(160, 200) (260, 280) late
(110, 150) (210, 230) assign
```

每行前两组分别为 VMM 和探测的起止时刻。最后一项表示是否符合本例的时间与健康条件。程序瞬间就能算完这些数字，没有真的等待 280 毫秒。

### 跟着行号读完整程序

对照 [实验文件](../labs/boot.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–11 行 · 把假设写成可改动的输入

```python source
from dataclasses import dataclass


@dataclass(frozen=True)
class Plan:
    queue: int = 30
    disk: int = 80
    network: int = 50
    vmm: int = 40
    guest: int = 60
    probe: int = 20
```

- **1 行**　导入数据类。
- **4–5 行**　冻结一份参数，避免计算中途修改同一轮假设。
- **6–8 行**　排队、磁盘和网络准备是三个独立的时长，单位均为毫秒。
- **9–11 行**　后续分别计入 VMM、来宾启动和服务探测。

#### 第 14–22 行 · 把持续时间变成开始与结束时刻

```python source
def timeline(plan, parallel=True):
    spans = {}

    def add(name, start):
        cost = getattr(plan, name)
        if type(cost) is not int or cost < 0:
            raise ValueError(name)
        spans[name] = (start, start + cost)
        return start + cost
```

- **14–15 行**　每次调用新建 spans 字典，用阶段名称查时间区间。
- **17–18 行**　内部函数根据名字取得计划中的时长。getattr(plan, "disk") 相当于 plan.disk。
- **19–20 行**　拒绝负数、布尔和小数，统一使用非负整数毫秒。
- **21–22 行**　记录区间，返回结束时刻供后续阶段使用。

#### 第 24–30 行 · 真正改变依赖的是哪一行

```python source
    admitted = add("queue", 0)
    disk = add("disk", admitted)
    net = add("network", admitted if parallel else disk)
    built = add("vmm", max(disk, net))
    running = add("guest", built)
    add("probe", running)
    return spans
```

- **24–25 行**　从时刻 0 开始排队，获准后准备磁盘。
- **26 行**　并行时网络与磁盘同起步，串行时网络等磁盘结束。函数调用本身仍依次执行。
- **27 行**　使用较晚的结束时刻作为汇合点，防止只准备好一种资源就启动。
- **28–30 行**　串起来宾与探测，最后返回所有阶段的区间。

#### 第 33–38 行 · 用两个条件决定派发

```python source
def admit(spans, deadline, healthy):
    if healthy is not True:
        return "hold"
    if spans["probe"][1] > deadline:
        return "late"
    return "assign"
```

- **33–35 行**　即使很快，探测没有明确通过也先 hold。健康结论作为独立输入提供。
- **36–37 行**　从时刻零算起，检查最终探测是否超过截止时刻。此处允许恰好压线完成。
- **38 行**　两项都满足才返回 assign，程序没有真的分配机器。

#### 第 41–44 行 · 保持成本不变只改并行关系

```python source
if __name__ == "__main__":
    for overlap in (False, True):
        trace = timeline(Plan(), overlap)
        print(trace["vmm"], trace["probe"], admit(trace, 250, True))
```

- **41–43 行**　固定计划，先串行再并行。
- **44 行**　打印两个里程碑和派发结论，两次均假定探测通过。

### 项目练习 · 把 40 毫秒花在不同地方

保存为 `critical.py`，运行 `python -B critical.py`。想象你能让一项准备工作缩短 40 毫秒，两种选择分别能给用户省多少？

```python
from labs.boot import Plan, timeline, admit

for plan in (Plan(), Plan(network=10), Plan(disk=40)):
    spans = timeline(plan)
    print(spans["probe"][1], admit(spans, 220, True))
    assert admit(spans, 250, False) == "hold"
```

预期为 230 late、230 late、200 assign。磁盘从 80 降到 40 后，网络的 50 成了瓶颈，所以最终只节省 30 毫秒。再把磁盘降到 20，检查是否还会更快。最后一个断言验证任何一次探测失败都不能因为速度快而放行。

## 🟠 进阶篇 · 从 Firecracker 区分创建与运行

先看 [Firecracker v1.12.0 构建入口第 199–241 行](https://github.com/firecracker-microvm/firecracker/blob/15e7490687368f20b572fe045fe377df3df54f32/src/vmm/src/builder.rs#L199-L241)。程序取得启动配置、分配来宾内存、创建 VMM 和 vCPU，注册内存区域并加载内核。再看 [第 318–328 行](https://github.com/firecracker-microvm/firecracker/blob/15e7490687368f20b572fe045fe377df3df54f32/src/vmm/src/builder.rs#L318-L328)，vCPU 线程初始处于暂停状态。最后到 [第 353–366 行](https://github.com/firecracker-microvm/firecracker/blob/15e7490687368f20b572fe045fe377df3df54f32/src/vmm/src/builder.rs#L353-L366)，构建函数返回之后才调用 resume_vm。这里仍没有报告助手的业务就绪证据。

在终端执行 `python -B -m pdb labs/boot.py`，输入 `b 27`、`c`、`p (disk, net)`。串行结束时刻是 (110, 160)。输入 `c` 后再打印，得到 (110, 80)。执行 `n` 和 `p spans["vmm"]`，核对第二轮为何从 110 开始。用 `q` 退出。

如果日志显示 VMM 几十毫秒就绪、用户却等了数秒，按同一任务编号串起排队、资源准备、来宾启动和应用探测，统一起点。不要把两个重叠阶段的耗时直接相加，也不要用不同机器未对齐的本地时钟直接相减。

## 🔴 架构篇 · 怎样选边界和预算

可信、短时、依赖简单的作业可以评估容器。需要独立来宾内核、设备需求简单且调度频繁时可评估 MicroVM。需要完整操作系统、特定设备或桌面接管时，先检查通用虚拟机的兼容性。选择依据还包括运行时维护、更新周期、隔离验证和故障恢复成本。

假设为每个实例预留 256 MiB 来宾内存，加 32 MiB 管理开销，40 个同时驻留约需 11,520 MiB，即 11.25 GiB。未计宿主系统、缓存和峰值。预热能减少等待，却要为闲置容量付费，还要验证交接前是否已清理旧资料。

上线时分别测量从用户提交到最小任务成功的延迟、超时率和探测失败率。若新版探测误放行，停止新派发并恢复旧探测，已启动的实例按任务状态核对后再回收。

## 自测、面试与交付

- **L1**　为什么来宾内核已经启动仍不能说明预览工具可用？
- **L2**　网络准备改成 110 毫秒，其余不变，并行总耗时多少？
- **L3**　把截止时间从 230 改为 229，验证边界。
- **L4**　磁盘优化了 60 毫秒，为什么用户只少等 30 毫秒？
- **L5**　选择容器或 MicroVM 时，需要哪些实测资料才能做决定？

[本章参考答案](../solutions/boot.md) · [实验源码](../labs/boot.py) · [自动测试](../tests/test_boot.py) · [课程地图](../project/CURRICULUM.md)
