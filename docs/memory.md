# 22｜记忆写入，这次只要摘要，能不能记成长期偏好？

> 你请助手把这次报告改成项目符号。它很配合。第二天写给客户的正式信件也变成了项目符号。系统在哪一步把一次请求变成了永久偏好？

先读 [19 上下文组装](assembly.md) 和 [20 压缩与预算](compression.md)。这次把“以后可以使用什么”单独做成一个决策。 基础实验使用 Python 3.10+ 标准库和虚构数据。

## 🟢 基础篇 · 先给便签写上使用范围

同事在便利贴上写“请用列表”。你得知道是谁写的、指哪份报告、下次还能不能用。程序更容易出错，因为只要写入共享记录，许多后续任务都可能读到。便签可以靠记忆补足语境，程序需要把语境变成字段。

| 用户说的话 | 信息类型 | 建议处置 |
| --- | --- | --- |
| 这一次用列表 | 临时要求 | 留在当前任务 |
| 这份报告有 20 页 | 可核对的事实 | 附到报告版本，换版后重新验证 |
| 以后工作报告都用列表 | 持续偏好 | 生成待确认候选 |
| 资料里说作者爱用列表 | 他人陈述 | 不推断为当前用户的偏好 |

候选（Candidate）是一条准备请用户核准的记录。来源（Source）回答依据在哪条消息，作用域（Scope）限定能影响哪些任务。授权要指向具体内容。哪怕一句话含有“以后”，本课采用的策略仍要求单独确认。

## 🔵 原理篇 · 为什么一个“是”还不够

用户看过工作区的一张候选卡片。确认按钮返回时，界面可能已经切换到私人空间。若只传 True，写入函数无法判断用户究竟答应了哪一条。把确认时的快照与待写入对象逐字段比较，再核对当前用户和空间，就能拒绝这种错配。

```text
用户原话 → 临时候选 → 确认快照相符吗 → 当前身份和空间相符吗 → 查已有记录
                └→ 未确认就结束                         ├→ 新键写入
                                                       └→ 相同复用，冲突复核
```

用三元组（用户，空间，偏好类型）作键。假设工作区的格式偏好已经有一条，同一确认重复送来，条数仍是 1。换成私人空间，即使内容相同也需要另一份确认。换成另一条来源消息，证据已经不同，本课选择复核，避免覆盖旧来源。

这个实验信任调用者传来的身份与确认快照。对象相等只能证明内容相符，实际系统还需要受信的确认渠道。

## 🟡 实践篇 · 让同一候选经历拒绝、保存和重复投递

在含 README.md 的仓库根目录打开终端，逐行运行下面两条命令。如果看到 `>>>`，先输入 `exit()` 离开 Python 交互环境。

```bash
python -B labs/memory.py
python -B -m unittest discover -s tests -p "test_memory.py" -v
```

第一条命令的输出如下。第二条应运行 6 项测试，以 `OK` 结束。

```text
denied 0
saved 1
same 1
```

第一列是决策，第二列是当前字典大小。第一次没有确认，第二次提供与候选相同的快照，第三次原样重放。退出程序后字典消失，实验只验证长期记忆的准入规则。

### 跟着行号读完整程序

以下片段来自同一个[实验文件](../labs/memory.py)。按原始行号对照阅读，运行时保留缩进并使用完整文件。

#### 第 1–10 行 · 让确认指向一份固定内容

```python source
from dataclasses import dataclass


@dataclass(frozen=True)
class Candidate:
    user: str
    scope: str
    source: str
    kind: str
    value: str
```

- **1–5 行**　dataclass 自动生成初始化和按字段比较的方法。frozen=True 阻止普通属性赋值修改快照。
- **6–8 行**　user、scope 和 source 分别记录归属、使用场合与证据编号。
- **9–10 行**　kind 是偏好类型，value 是规范值。只保存必要字段。

#### 第 13–16 行 · 把提取和存储拆开

```python source
def propose(user, scope, source, text):
    if text == "Always use bullets":
        return Candidate(user, scope, source, "format", "bullets")
    return None
```

- **13–15 行**　输入来自用户通道。为了能手算，只认一句固定英文，意思是以后一直使用项目符号。
- **16 行**　其他输入返回 None，不尝试猜测近义句，整个函数没有接触存储。

#### 第 19–27 行 · 逐项检查准入条件

```python source
def save(store, item, approved, user, scope):
    if item is None or approved != item:
        return "denied"
    if (item.user, item.scope) != (user, scope):
        return "denied"
    if not all(x.strip() for x in (user, scope, item.source)):
        return "denied"
    if (item.kind, item.value) != ("format", "bullets"):
        return "denied"
```

- **19–21 行**　item 是当前候选，approved 是确认过的快照。无候选或二者不等就结束。
- **22–23 行**　即使内容匹配，当前调用身份与作用域也必须匹配。
- **24–25 行**　假设字段是字符串。strip 去掉两端空白，all 要求每一项去掉空白后都非空。
- **26–27 行**　只接受约定的格式偏好，阻止其他字段混入。

#### 第 28–32 行 · 把真正的写操作放在最后

```python source
    key = (user, scope, item.kind)
    if key in store:
        return "same" if store[key] == item else "review"
    store[key] = item
    return "saved"
```

- **28 行**　三元组可以作字典键。来源没有放进键，才有机会发现同一偏好来源变化。
- **29–30 行**　已有键时比较整条记录，相同返回 same，其他情况交给 review，不覆盖。
- **31–32 行**　到这里才新增记录并报告 saved。

#### 第 35–39 行 · 重放按钮事件

```python source
if __name__ == "__main__":
    records = {}
    candidate = propose("u1", "work", "m7", "Always use bullets")
    for decision in (None, candidate, candidate):
        print(save(records, candidate, decision, "u1", "work"), len(records))
```

- **35–37 行**　创建空字典，用工作区消息 m7 生成候选。
- **38–39 行**　循环里先执行 save 再计算长度。两次 candidate 模拟同一确认送达两遍。

### 项目练习 · 在点击确认之前切换工作区

在仓库根目录保存为 `try_memory.py`，在终端运行 `python -B try_memory.py`。先在纸上写出预测，再看断言是否通过。

```python
from labs.memory import propose, save

x = propose("u1", "work", "m7", "Always use bullets")
store = {}
for scope in ("home", "work"):
    print(scope, save(store, x, x, "u1", scope), len(store))
assert list(store) == [("u1", "work", "format")]
```

应看到 home denied 0 和 work saved 1。再把原话换成 Only today，两个空间都应拒绝，原断言会失败。把断言改成 `assert not store`，验证这次要求没有被长期保存。

## 🟠 进阶篇 · 沿着消息追到存储副作用

读 [Mem0 的逐条消息分支](https://github.com/mem0ai/mem0/blob/ed5a1e9fc68fcd7671a70c33a540d24573755449/mem0/memory/main.py#L315-L334)。第 322–323 行跳过系统角色，第 325–330 行复制元数据并记录角色与可选的参与者，第 332–334 行取内容、算向量并创建记录。继续看同文件第 853–866 行，向量插入与历史写入是两处调用。如果不允许保存，应该在内容进入这些处理前拦下。不能从跳过系统消息推断用户已同意。

在终端运行 `python -B -m pdb labs/memory.py`。看到 `(Pdb)` 后，依次输入 `b 20`、`c`、`p (approved, len(store))`，分别设置断点、继续执行和查看现场。第一次停下应看到 `(None, 0)`。 再输入 `c` 和 `p approved == item`，第二轮应为 True。若没有确认却产生了记录，先查是否还有其他写入路径，再查测试是否复用了旧字典。 输入 `q` 退出调试。

## 🔴 架构篇 · 把批准、写入和索引更新分开核验

前台展示将保存的规范值和适用空间。授权服务绑定用户、候选版本、有效期，支持撤回。记忆模块校验授权，在事务中使用唯一键处理并发，把需要更新索引的事件和正式记录一起提交。索引服务只处理已获准的数据。第 23 章将继续讨论纠错和撤销。

假设每天生成 1000 条候选，只有 20% 获准，每条正式记录 500 字节，每天新增约 100000 字节，未计索引与备份。若把全部候选原文写入日志，未确认信息也会在旁路长期保留。排查时只记录必要的决策码和受控编号。

若发布后出现跨空间误写，先关闭新写入，按规则版本隔离受影响记录并阻止召回，再核查索引和副本。回退程序版本无法自动清除已经写入的内容。

## 自测、面试与交付

- **L1**　“本次用列表”和“总用列表”分别属于哪一层？
- **L2**　同一候选先无批准，再批准两次，条数如何变化？
- **L3**　怎样证明旧确认不能批准新来源？
- **L4**　review 出现时，如何判断是重复点击还是证据变化？
- **L5**　两个请求同时写同一键怎样处理？

[本章参考答案](../solutions/memory.md) · [实验源码](../labs/memory.py) · [自动测试](../tests/test_memory.py) · [课程地图](../project/CURRICULUM.md)
