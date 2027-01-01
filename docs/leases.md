# 33｜Worker 与工具编排，迟到的结果还能写回来吗

> A 领取报告后失去联系，系统把任务交给 B。B 正在处理时，A 突然返回了旧结果。谁有权把状态改成完成？

先看 [第 32 章](events.md)的事件序号，再区分本课的派发代次。实验用 Python 3.10+，虚拟时间由我们逐次给出，按非负、单调不减的整数秒推进。程序只模拟单个任务在一个权威调度方上的串行处理。

## 🟢 基础篇 · 把永久占用改成一份会到期的约定

图书馆只剩一间讨论室。甲预约 9 点至 10 点，10 点开始乙接手。甲即使还拿着旧预约单，也不能凭它把乙的预约改掉。如果甲下周又订了一次，仅核对姓名同样不够，必须确认是哪一次预约。

- **租约 Lease** 给执行者一段有限的处理资格，记录谁持有和何时到期。
- **续期 Renew** 在原资格仍有效时延长使用时间。过期后需要重新领取。
- **代次 Epoch** 是每次成功领取都增加的编号，用来区分同名 Worker 的不同执行尝试。
- **取消 Cancel** 由控制方终止任务，阻止继续交付。已经在外部发生的动作还需要查回执。

先拆开两个常混淆的问题。某个 Worker 没有发消息，可能在计算、暂停或失去网络。超时告诉调度器可以启动接管流程，却无法证明旧进程已经消失。**要让接收端有能力拒收旧结果。**

### 读懂这份任务卡

```text
任务 r1
├─ state   ready 表示未进入终态，可能已经有人领取
├─ owner   当前或最近一次的执行者
├─ epoch   第几次成功领取
├─ until   到达这个时刻即失效
└─ result  通过写入条件后留下的结果
```

ready 在这个小模型中只表示未完成且未取消。还要看时间，才能判断是空闲还是在租。比如 owner 仍写着 A，until 是 5，当前已经到 6，A 的名字还在卡上，权限已经失效。

## 🔵 原理篇 · 从三个反例推出写入条件

只记是否完成，A 能在 B 接手后抢先写入。再检查执行者姓名，若接手人也叫 A，旧消息仍会混进来。再检查代次，若旧租约刚到期却还没有新领取，代次尚未变化。最后还要检查当前时间。

本实验以单个 Job 对象确定任务范围。给它的提交必须同时满足下面四项。

```text
任务仍为 ready
且 已经发过至少一张票
且 (执行者, 代次) 等于当前记录
且 权威时刻 < 到期时刻
```

| 时刻 | 调度动作 | 当前票与截止时刻 | 验收结果 |
| --- | --- | --- | --- |
| 0 | 甲领取 5 秒 | A,1 到 5 | 允许 |
| 4 | 乙想提前领取 | A,1 到 5 | 拒绝 |
| 5 | 乙重新申请 | B,2 到 10 | 允许 |
| 6 | 甲交付 | B,2 到 10 | 旧代次被拒 |
| 7 | 乙交付 | 状态变 done | 保存 new |
| 8 | 乙再次交付 | done | 不覆盖第一次结果 |

第 5 秒同时是旧资格的失效点和新资格的最早开始点。若旧判断用了小于等于，新判断又允许到点领取，同一边界时刻就可能产生互相矛盾的判断。

### 续期多频繁

假设租约 12 秒，每隔 4 秒尝试续一次。上次成功在第 0 秒，下次正常发起时间为第 4 秒，到期前还剩 8 秒。若进程暂停 5 秒，再遇 3 秒通信延迟，确认恰好在 12 秒才到，按照严格小于的规则已经太晚。更短间隔增加余量，也增加调度方压力。例如持续有 1200 个执行者，每 4 秒一次，均匀摊开约每秒 300 次，改成每 2 秒就变成 600 次。实际峰值还受集中唤醒和重试影响。

## 🟡 实践篇 · 用数字时钟复现一次接管

在仓库根目录执行。无需真的拔网线或结束进程，传入的 now 就是这次调用在实验时间轴上的位置。

```bash
python -B labs/leases.py
python -B -m unittest discover -s tests -p test_leases.py -v
```

应依次看到 False、True、done new。第一行只说明旧提交没有被接纳，无法证明 A 没有执行过工具。第二行确认新提交被接收。最后一行再核对保存下来的内容。

把下面一行放进终端。A 没有续期，B 也没有接管，A 在恰好第 5 秒交付。结果仍应为 False。

```bash
python -B -c "from labs.leases import Job; j=Job(); a=j.claim('A',0); print(j.finish(a,5,'late'))"
```

若把交付时间换成 4，同一个案例就返回 True。每次命令都创建一个新对象，避免上一次的 done 影响比较。

### 跟着行号读完整程序

对照 [实验文件](../labs/leases.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–10 行 · 用类描述一份有状态的任务

```python source
from dataclasses import dataclass


@dataclass
class Job:
    epoch: int = 0
    owner: str = ""
    until: int = 0
    state: str = "ready"
    result: str | None = None
```

- **1 行**　dataclass 会根据声明的字段生成初始化方法，减少重复赋值。
- **4–5 行**　class 描述一类对象，Job() 才创建一份新的任务记录。前面的装饰器让 Python 帮我们处理声明。
- **6–8 行**　初始代次和到期时刻是零，持有人为空字符串。还没发出的票不能通过校验。
- **9–10 行**　任务尚未进入终态。str 与 None 之间的竖线表示结果可以是文字或暂时没有值。类型标注本身不会自动检查参数。

#### 第 12–19 行 · 领取时只改变一份记录

```python source
    def claim(self, worker, now, ttl=5):
        if not worker or ttl <= 0:
            raise ValueError("bad lease")
        if self.state != "ready" or now < self.until:
            raise RuntimeError("unavailable")
        self.epoch += 1
        self.owner, self.until = worker, now + ttl
        return worker, self.epoch
```

- **12 行**　self 指当前 Job 实例。ttl 是本次资格的持续秒数，省略时使用 5。
- **13–16 行**　不接受空持有人和非正期限。已经完成、已取消或还有有效持有人时拒绝再次领取。
- **17–18 行**　每次领取都增加代次，写下持有人和新截止时刻。调用方不选择代次。
- **19 行**　返回二元组作为本次票据。真实服务还需绑定任务、租户以及受信任的身份，这张票自身没有身份验证能力。

#### 第 21–29 行 · 在同一个地方定义资格

```python source
    def valid(self, ticket, now):
        return (self.state == "ready" and now < self.until
                and ticket == (self.owner, self.epoch) and self.epoch > 0)

    def renew(self, ticket, now, ttl=5):
        if ttl <= 0 or not self.valid(ticket, now):
            return False
        self.until = max(self.until, now + ttl)
        return True
```

- **21–23 行**　四个判断缺一不可。and 只在前面的判断通过后才继续比较。
- **25–27 行**　续期使用与提交相同的有效性判断。不能用续期把一张已经失效的票救活。
- **28–29 行**　取原截止和本次计算截止中的较大者，较短的新期限不会意外缩短原资格。返回 True 表示请求已接受。

#### 第 31–39 行 · 工具结果何时能进入状态

```python source
    def finish(self, ticket, now, value):
        if not self.valid(ticket, now):
            return False
        self.result, self.state = value, "done"
        return True

    def cancel(self):
        if self.state == "ready":
            self.state = "cancelled"
```

- **31–33 行**　结果先留在参数 value 中。校验不通过就返回 False，保留原记录。
- **34–35 行**　在单线程顺序演示里写入内容并改成 done。这行 Python 赋值不提供数据库事务保证。
- **37–39 行**　取消只改变还没结束的任务。完成后再取消不会撤掉结果，若确实需要撤回应另外建补偿操作。

#### 第 42–48 行 · 故意交错两次执行

```python source
if __name__ == "__main__":
    job = Job()
    old = job.claim("A", 0)
    new = job.claim("B", 5)
    print(job.finish(old, 6, "old"))
    print(job.finish(new, 7, "new"))
    print(job.state, job.result)
```

- **42–45 行**　创建一份工作，先让 A 领取，再让 B 在首个到期时刻接手。两个变量都保留，便于复现旧消息。
- **46–47 行**　先交旧结果再交新结果，能验证失去资格时即使还没有新结果也会被拒绝。
- **48 行**　同时看终态和内容，避免只测布尔值却漏掉错误写入。

### 项目练习 · 把耗时工具放在两次资格检查中间

新建 `my_worker.py`，执行 `python -B my_worker.py`。这里用非常短的格式转换模拟工具，真正关心的是工具执行期间调度方的状态有没有变化。

```python
from labs.leases import Job

job = Job()
ticket = job.claim("A", 0)
assert job.valid(ticket, 1)
output = "pages=25".upper()
assert job.renew(ticket, 3)
print(job.until)
job.cancel()
print(job.finish(ticket, 6, output), job.state, job.result)
```

第一次看到 8 和 False cancelled None。尽管续期成功且第 6 秒尚未到期，取消已经使资格失效。只删掉练习文件中的 `job.cancel()` 再运行，观察结果变为 True done PAGES=25。最后保留取消语句，将它移动到成功提交之后，此时取消无法撤回已完成的业务结果。

新手常问，既然提交时还要检查，为什么派发前也要检查？前一次可以避免已经取消的任务继续浪费成本，后一次防止执行过程中发生的变化污染记录。

## 🟠 进阶篇 · 对照成熟系统的续约失败处理

打开 [Kubernetes client-go v0.32.0 选主实现 17–27 行](https://github.com/kubernetes/client-go/blob/0d554618e21a4605cafd4264a685b916d2c024e9/tools/leaderelection/leaderelection.go#L17-L27)。文件开头明确说明选主本身无法保证只有一个客户端仍在扮演领导者。这也是为什么我们要单独讨论写入方如何排除旧持有人。该库还有关于本地时间观察的说明，不能把不同机器的时钟读数直接当成本课的统一时间轴。

跟到 [278–305 行](https://github.com/kubernetes/client-go/blob/0d554618e21a4605cafd4264a685b916d2c024e9/tools/leaderelection/leaderelection.go#L278-L305)。在续约期限内按照重试周期尝试更新，成功则结束这一轮，失败后记录状态并发出取消信号。只有配置允许时才尝试主动释放。发送取消信号和所有旧工具调用都已停止之间仍有时间差。这是对照阅读，实验没有部署 Kubernetes。

用 `python -B -m pdb labs/leases.py`，输入 `b 32`、`c`、`p ticket`、`p (self.owner,self.epoch,self.until,now)`。第一次应看到 A,1 与 B,2,10,6。再按 `c`，检查第二次提交的票。若出现错误放行，先核对任务标识、代次和权威时刻，再检查是否有绕过条件的直接赋值。

## 🔴 架构篇 · 在真正保存结果的地方做条件更新

多进程系统里，先读数据库、在 Python 中判断、再无条件写回，会留下竞争窗口。检查通过后别人可能已经接手。把判断和写入合为同一条带条件的更新，下面是关系库中的示意。假设调用方已核验身份，截止时间与当前时间来自同一个权威时钟。

```sql
UPDATE jobs
SET state = 'done', result = :result
WHERE task_id = :task AND state = 'ready'
  AND owner = :worker AND epoch = :epoch
  AND lease_until > :trusted_now
```

要求 task_id 唯一，提交成功且影响一行后才确认接收。影响零行可能是取消、过期、已提交或编号写错，先查权威状态。领取、续期、取消同样需要受条件保护，重启后代次不能回到旧值。

如果工具已经发出了邮件，本地拒绝晚到的结果不会收回邮件。外部效果需要稳定的业务幂等键和回执核对。让工具平台按业务动作查账，无法确认就转人工。回滚新调度器时先停止新派发，保留已经写入的代次和回执，避免让旧票重新有效。

## 自测、面试与交付

- **L1**　任务号、事件序号与领取代次各指什么？
- **L2**　A 在 0 领取，3 秒续期 5 秒，8 秒提交能否通过？
- **L3**　让同名 A 重新领取，验证第一次的票已失效。
- **L4**　面试追问，为什么只在调用工具前检查资格仍会写错结果？
- **L5**　把本实验搬到多进程数据库，哪些操作需要原子条件？

[本章参考答案](../solutions/leases.md) · [实验源码](../labs/leases.py) · [自动测试](../tests/test_leases.py) · [课程地图](../project/CURRICULUM.md)
