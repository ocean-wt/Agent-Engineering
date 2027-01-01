# 52｜沙箱池与快照，怎样少等两百毫秒，又不接手别人的草稿？

> 第一位用户结束任务后，下一位立刻要一台环境。把刚用完的电脑交给他最快，可上面还有上一人的资料。有没有办法提前准备环境，同时让每个人从干净的起点开始？

建议先读 [第 50 章](access.md) 和 [第 51 章](boot.md)。本章用 Python 3.10+ 模拟一个只发放一次的预热池。你会验证异常后的清理、旧版本拒绝和冷暖启动差异。所有时间均为假设值，没有部署容器或恢复真实机器快照。

## 🟢 基础篇 · 先分清模板、空闲实例和使用中的实例

考试前，管理员先装好统一软件，再提前准备几台空白电脑。学生来时领取一台，自己的文件只能在领取后写入。下一场考试可以继续使用同一份安装模板。若把已经答题的屏幕和内存一起存回模板，后面的人就可能看到上一场内容。

| 名词 | 解决的事 | 本课的表示 |
| --- | --- | --- |
| 基线 Baseline | 规定新实例应当有什么 | 只有 tool=v1 |
| 快照 Snapshot | 保存某个时间点的状态，供后续恢复 | 本例仅用不可变的配置条目代表干净起点 |
| 预热 Warm-up | 把部分创建工作提前做完 | 预先构造独立字典 |
| 空闲池 Idle pool | 保存已就绪、未分配的实例 | idle 列表 |
| 租户 Tenant | 区分资料属于哪个使用方 | A 和 B 两个虚构标识 |
| 销毁与补充 | 结束旧实例，再从干净来源准备新实例 | 清空已领字典，不把它放回空闲列表 |

真实快照可以包含磁盘、内存和设备状态，恢复后还可能需要重新建立连接、配置网络与验证版本。快照创建时间要选在注入租户资料之前。一个对象叫“干净快照”，不能证明它真的没有残留。

## 🔵 原理篇 · 预热省下的是用户到达后的等待

假定临时创建到可用要 230 毫秒，领取已准备好的环境并核对只要 30 毫秒。请求到来前有一台空闲环境，连续来了两人，期间没有补货。第一人等待 30，第二人等待 230。平均每人 (30 + 230) ÷ 2 = 130 毫秒，最慢的人仍等了 230 毫秒。

```text
受控基线 → 提前复制到独立实例 → 等待领取
                                ↓
请求 → 有空闲就取走，否则新建 → 检查基线 → 绑定租户
                                ↓
                     正常结束或异常 → 清理并退出使用
```

如果检查失败，先丢弃该实例，本次不分配。用过的对象也不重新入池。这样只需证明新实例来自干净起点，并保证发放后不会被第二人再次领取。实际系统还要保证从池中取走这一操作具有原子性。

设预热命中比例为 h，按刚才的简化假设，平均等待为 30h + 230(1−h) = 230 − 200h 毫秒。若目标平均等待不超过 70 毫秒，命中比例至少要达到 80%。推导忽略了排队、创建失败和后台补货争用，不能用来承诺尾部延迟。

## 🟡 实践篇 · 先预测，再从仓库根目录运行

在终端逐行执行以下命令。第一条运行实验，第二条运行本章的自动测试。

```bash
python -B labs/pool.py
python -B -m unittest discover -s tests -p "test_pool.py" -v
```

程序输出如下，测试应以 `OK` 结束。

```text
A warm 30 None
after {}
B cold 230 None
after {}
```

领取时最后一列表示有没有旧草稿。A 和 B 都读到 None。after 说明退出代码块后，原字典内容已清空。程序没有真的睡眠 30 或 230 毫秒。

### 跟着行号读完整程序

对照 [实验文件](../labs/pool.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–4 行 · 只快照公共工具配置

```python source
from contextlib import contextmanager


BASELINE = (("tool", "v1"),)
```

- **1 行**　contextmanager 允许用生成器实现进入和退出 with 时的操作。
- **4 行**　元组里只有不可变字符串，便于每次构造一份新的字典。若保存可变嵌套对象，浅拷贝仍可能共享内部内容。

#### 第 7–11 行 · 准备独立的空闲实例

```python source
class Pool:
    def __init__(self, warm):
        if type(warm) is not int or warm < 0:
            raise ValueError("warm count")
        self.idle = [dict(BASELINE) for _ in range(warm)]
```

- **7–10 行**　构造池时要求非负整数，零表示每次都临时创建。
- **11 行**　列表推导每次都调用 dict(BASELINE)。若写成同一个字典重复多次，会产生多个指向同一对象的引用。

#### 第 13–22 行 · 领取会消费空闲名额

```python source
    @contextmanager
    def acquire(self, tenant):
        if not isinstance(tenant, str) or not tenant.strip():
            raise ValueError("tenant")
        if self.idle:
            box = self.idle.pop()
            path, ms = "warm", 30
        else:
            box = dict(BASELINE)
            path, ms = "cold", 230
```

- **13–16 行**　装饰器把 acquire 变成上下文管理器。进入时先验证租户，避免无效请求拿走名额。
- **17–19 行**　pop 取出并移除一项，记录预热路径与假设耗时。
- **20–22 行**　空池时从基线构造全新字典，采用冷启动耗时。本章没有后台补给线程。

#### 第 23–30 行 · 先核验，再交接，最后清理

```python source
        if box != dict(BASELINE):
            box.clear()
            raise RuntimeError("discarded")
        box["tenant"] = tenant
        try:
            yield box, path, ms
        finally:
            box.clear()
```

- **23–25 行**　与基线逐项比较。多出旧草稿或工具版本不符都会清空并报错。
- **26 行**　确认通过后才写入租户身份，避免把个人内容固化在起点里。
- **27–28 行**　yield 暂时交出实例、路径和等待值，让 with 中的任务运行。
- **29–30 行**　正常离开或 Python 异常退出都会进入 finally。已领取对象不会回到 idle。

#### 第 33–39 行 · 让两人连续到达

```python source
if __name__ == "__main__":
    pool = Pool(1)
    for who in ("A", "B"):
        with pool.acquire(who) as (workspace, mode, cost):
            print(who, mode, cost, workspace.get("draft"))
            workspace["draft"] = who + "-notes"
        print("after", workspace)
```

- **33–35 行**　预热一台，安排 A 和 B 两个请求。
- **36–38 行**　先读取旧草稿，再写个人便签，便于看出下一位是否接触到残留。
- **39 行**　离开 with 后观察同一对象的内容。清空这个对象无法撤回已被其他对象复制的内容。

### 项目练习 · 让第一个任务中途失败

保存为 `pool_failure.py`，执行 `python -B pool_failure.py`。把第一个任务改为刚写便签就失败，再看下一位领到什么。

```python
from labs.pool import Pool

pool = Pool(2)
try:
    with pool.acquire("A") as (a, _, _):
        a["draft"] = "A-notes"
        raise RuntimeError("interrupted")
except RuntimeError as error:
    print(error, a)
with pool.acquire("B") as (b, mode, ms):
    print(mode, ms, b)
    assert a is not b and "draft" not in b
assert a == b == {}
```

先打印 interrupted 和空字典，B 仍使用第二台预热实例，只有公共工具与自己的身份。把 Pool(2) 改成 Pool(1)，B 应改走 cold。这个对照把“旧实例得到清理”和“下一位有空闲实例可用”分成两条独立验收。

## 🟠 进阶篇 · 看真实池怎样处理空闲不足

阅读 [OpenSandbox 同步池第 265–316 行](https://github.com/opensandbox-group/OpenSandbox/blob/7dcae998717577737933d923568f128adea4dc2e/sdks/sandbox/python/src/opensandbox/sync/pool.py#L265-L316)。领取前先核对生命周期与运行代次，再尝试从状态存储获取剩余有效期足够的空闲实例。状态存储不可用时，不同策略决定能否继续走直接创建路径。再读 [第 463–486 行](https://github.com/opensandbox-group/OpenSandbox/blob/7dcae998717577737933d923568f128adea4dc2e/sdks/sandbox/python/src/opensandbox/sync/pool.py#L463-L486)，这里区分取不到空闲项、连接失败与回退创建。实际 SDK 还有健康检查、生命周期管理和故障处理，本例只提取关键选择。

执行 `python -B -m pdb labs/pool.py`，输入 `b 30`、`b 39`、`c`、`p box`，能看到 A 的便签。继续输入 `c` 和 `p workspace`，退出后得到空字典。输入 `q` 退出。若两个租户同时拿到了同一个对象，优先检查第 11 行是否误用了列表乘法。

还有一种故障不经过 finally。进程被强制终止或机器失联时，远端实例可能仍在。生产系统需要租期、外部回收器和资源对账，无法证明干净的实例不能重新派发。

## 🔴 架构篇 · 把速度、成本和隔离放在同一张表上

如果每个预热实例驻留 256 MiB，常驻 16 台就要 4096 MiB，即 4 GiB，还没有计算使用中实例与宿主开销。每秒到达 4 个任务、平均每个运行 10 秒，在稳定负载下平均约有 40 个使用中实例。空闲上限 16 并不能把总量控制在 16，必须单独设置活跃配额。

发布快照时记录版本、构建来源与健康检查结果。按版本划分空闲池，先放入少量新实例，用虚构资料验证旧文件不可见、必要工具能启动、网络策略正确。发现残留时立即暂停该批次发放、隔离待查实例，并从已验证基线重建。不能靠“重新启动了一次”推断个人资料已经消失。

比较冷暖方案时分开记录命中率、首次可用时间的高分位数、丢弃次数与闲置资源成本。启动快但无法证明隔离的方案不满足交接条件。

## 自测、面试与交付

- **L1**　快照、空闲实例与使用中的实例有什么区别？
- **L2**　冷启动 230 毫秒、预热领取 30 毫秒，命中率 60% 时平均等待多少？
- **L3**　主动给池中的待发实例加入旧草稿，验证它不能进入任务体。
- **L4**　为什么正常退出时执行 finally 仍不足以保证远端环境被回收？
- **L5**　打算把空闲池从 8 台扩到 16 台，要核对哪些证据？

[本章参考答案](../solutions/pool.md) · [实验源码](../labs/pool.py) · [自动测试](../tests/test_pool.py) · [课程地图](../project/CURRICULUM.md)
