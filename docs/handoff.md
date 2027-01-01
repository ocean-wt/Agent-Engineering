# 34｜上下文与执行交接，恢复后为什么读到另一份报告？

> 昨天核准的是 A=12、B=8。今天 B 改成了 13。电脑重启后，助手说“已按昨天的任务完成，共 25 页”。算术没错，任务却做错了。

先读 [第 31 章](recovery.md) 和 [第 33 章](leases.md)。使用 Python 3.10+ 的 JSON 和字典模拟快照、资料库与工具回执。你要复原昨天的输入，定位交接时丢失的字段，再决定哪些结果能进入报告。

## 🟢 基础篇 · 快递单能帮你找回哪一个包裹

把资料库想成档案室。任务号相当于卷宗号，版本相当于哪次修订，沙箱编号相当于分配的阅览室。只说“去拿那份报告”，接班人很容易拿走最新版。复印一张交接单也不能保证旧资料还在，更不能证明今天仍有进入阅览室的权限。

| 术语 | 作用 | 本章例子 |
| --- | --- | --- |
| 上下文 | 当前这一步做判断需要的信息 | 本轮看哪两份材料、预计收到哪个工具结果 |
| 快照 Snapshot | 在一个明确时点冻结交接所需的字段 | task=T、version=v1、box=lab-1 |
| 检查点 Checkpoint | 能从中恢复工作的位置和状态 | 本课只取其中的输入定位信息 |
| 沙箱 | 任务获得的受限执行环境 | 只用一个编号模拟环境归属 |
| 回执 Receipt | 工具声称执行了什么、结果是什么 | 同一组定位字段外加 pages |

聊天记录里的“沿用刚才那份”依赖当时的语境，重启后未必找得到指代对象。程序要保存能精确定位资料的引用，供接手者从受控存储中取回所需内容。

## 🔵 原理篇 · 恢复需要三份能对得上的证据

先分清谁有资格决定什么。当前调度记录决定现在准许处理的任务版本和环境。旧快照告诉你中断时正在做哪件事。工具回执说明它返回的数字属于哪次工作。如果三份记录全由同一份旧消息复制而来，就失去了独立核对的意义。

```text
快照文本 → 解码 → 逐项对照当前任务 → 按任务和版本查旧输入
                                      ↓
交给下一步 ← 复算数值 ← 比对回执中的任务、版本、环境
```

先算一个反例。只按任务 T 取最新资料，读到 v2 的 12 + 13 = 25。按 (T, v1) 读取，才是 12 + 8 = 20。如果新版本恰好仍是 20，比如把两份改成 11 和 9，仅核对总数也发现不了版本变化。所以先比身份，再比内容。

| 变化 | 应停的位置 | 恢复动作 |
| --- | --- | --- |
| 快照没有 box | 解析完，尚未读资料 | 从可信检查点还原分配记录 |
| 当前授权切到 v2 | 旧快照与任务不一致 | 新版重新规划，旧结果保留待核对 |
| v1 引用存在但内容已清理 | 查询资料库 | 恢复归档或报告缺失 |
| 工具在 lab-2 返回 20 | 回执归属不同 | 核对环境切换，拒绝直接沿用 |

这里把版本当作不可修改的标签，资料库按约定保存两个正整数。若允许就地替换 v1 的内容，单有标签无法复原旧输入。

## 🟡 实践篇 · 先预测，再从仓库根目录运行

在终端逐行执行以下命令。第一条运行实验，第二条运行本章的自动测试。

```bash
python -B labs/handoff.py
python -B -m unittest discover -s tests -p "test_handoff.py" -v
```

程序输出如下，测试应以 `OK` 结束。

```text
('verified', 20)
('receipt box', None)
('changed version', None)
```

正常路径虽然也能看到 v2，仍取回 v1。第二行只改了回执的环境。第三行只改调度记录的版本。失败后第二个位置都为 None，调用者应根据状态暂停，不能把缺失值补成零。

### 跟着行号读完整程序

对照 [实验文件](../labs/handoff.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–5 行 · 冻结交接单

```python source
import json


def pack(task, version, box):
    return json.dumps({"task": task, "version": version, "box": box})
```

- **1 行**　导入标准库 JSON 编解码工具。
- **4–5 行**　把三项定位信息编码为字符串。之后修改外部字典不会自动改掉这段文字。

#### 第 8–19 行 · 先验证旧计划是否仍适用

```python source
def resume(raw, expected, versions, receipt):
    try:
        plan = json.loads(raw)
    except json.JSONDecodeError:
        return "invalid snapshot", None
    if type(plan) is not dict:
        return "invalid snapshot", None
    for key in ("task", "version", "box"):
        if not isinstance(plan.get(key), str) or not plan[key]:
            return "missing " + key, None
        if plan[key] != expected[key]:
            return "changed " + key, None
```

- **8 行**　四个参数依次表示文本快照、可信调度记录、版本库和工具返回的字典。
- **9–12 行**　解析损坏的 JSON 时明确返回失败状态。
- **13–14 行**　合法 JSON 也可能是列表或空值。只接受对象。
- **15–17 行**　逐个检查必需字段，缺失、非字符串或空串都按不可用处理，报出第一个字段名。
- **18–19 行**　和当前调度记录逐项核对，防止给旧任务悄悄换版本。

#### 第 20–29 行 · 沿引用取回输入，核验工具回执

```python source
    ref = (plan["task"], plan["version"])
    if ref not in versions:
        return "missing input", None
    for key in ("task", "version", "box"):
        if receipt.get(key) != plan[key]:
            return "receipt " + key, None
    pages = receipt.get("pages")
    if type(pages) is not int or pages != sum(versions[ref]):
        return "bad result", None
    return "verified", pages
```

- **20–22 行**　用两个字符串组成的元组作字典键。缺失时没有回退到最新版本的路径。
- **23–25 行**　回执逐项与快照比对。缺字段时 get 返回 None，也会被拒绝。
- **26–28 行**　正整数资料由可信库提供。检查返回值确实为整数，再把指定版本的页数重新相加。
- **29 行**　只有经过这些步骤才把结果交出去。

#### 第 32–39 行 · 固定材料，改变一处交接

```python source
if __name__ == "__main__":
    raw = pack("T", "v1", "lab-1")
    active = {"task": "T", "version": "v1", "box": "lab-1"}
    files = {("T", "v1"): (12, 8), ("T", "v2"): (12, 13)}
    result = dict(active, pages=20)
    print(resume(raw, active, files, result))
    print(resume(raw, active, files, dict(result, box="lab-2")))
    print(resume(raw, dict(active, version="v2"), files, result))
```

- **32–34 行**　保存旧快照，同时单独准备当前调度记录。
- **35 行**　同一任务保留两个版本，v2 放在后面。
- **36–37 行**　组装并提交正确的 20 页回执。
- **38–39 行**　用 dict 构造副本，分别替换工具环境和当前版本，原始快照保持不变。

### 项目练习 · 让交接单少一个字段

在根目录保存为 `restore.py`，运行 `python -B restore.py`。模拟一个旧导出器只保存了它认识的两项字段。

```python
import json
from labs.handoff import pack, resume

current = dict(task="T", version="v1", box="room")
store = {("T", "v1"): (12, 8), ("T", "v2"): (12, 13)}
reply = dict(current, pages=20)
raw = pack(**current)
old = json.loads(raw)
del old["box"]
for text in (json.dumps(old), raw):
    print(resume(text, current, store, reply))
```

先看到 missing box，再看到 verified 和 20。`**current` 按名字把字典里的三项传给函数。恢复用的是先前保存的完整文本。若手头只有残缺副本，不能根据回执自报的环境反填审批信息。再从 store 删除 v1 条目，看看完整快照为什么也无法独立完成恢复。

## 🟠 进阶篇 · 指定检查点与获取最新检查点

对照 [LangGraph SQLite Saver 第 245–263 行](https://github.com/langchain-ai/langgraph/blob/72319860b86fce92239489bb278d7f775cb6d9af/libs/checkpoint-sqlite/langgraph/checkpoint/sqlite/__init__.py#L245-L263)。先取得检查点命名空间。提供检查点 ID 时，查询同时限定会话、命名空间和该 ID。省略时走另一个分支，按检查点 ID 降序取一条。两种查询目的不同。这个 ID 标记运行状态，本课的 version 标记输入修订，生产系统常常两者都要存。

执行 `python -B -m pdb labs/handoff.py`，在调试器中输入 `b 24`、`c`、`p (key, plan[key], receipt.get(key))`。首次对应 task。再用 `condition 1 key == "box"` 限制断点，连续两次输入 `c`，检查 `p (plan[key], receipt.get(key))`，会在第二份回执看到 lab-1 和 lab-2。用 `q` 退出。

定位线上故障先查保存前的字段清单，再看解码后有哪些键，最后查回执归属。只记录字段名、受控编号和拒绝原因。若只看一条“上下文错误”，很难分辨导出器漏字段还是环境被重新分配。

## 🔴 架构篇 · 保留引用会节省什么，又依赖什么

假设同一份 2 MiB 输入被 100 次检查点引用，每份引用记录占 200 字节。完整复制约需 200 MiB，复用一个不可变对象则约为 2 MiB 加 20,000 字节。估算忽略索引、压缩和冗余，资料每次都变时收益会下降。版本保留期限必须覆盖允许恢复的时间，同时服从用户删除和权限撤回要求。

Harness 保存步骤位置与定位信息，工具层验证输出格式、时效和来源，基础设施核对真实分配关系。这里假设调用者已给出有效字典和可信资料。生产还需租户、尝试编号、工具操作、有效期与当前授权，环境迁移后应重新分配并生成新的受控交接。数值能复算不代表远端写入一定成功。

升级快照格式前先回放新旧样本。遇到不认识的版本暂停派发，保留只读旧记录并切回兼容读取器。若上一步已向外部提交却没有回执，先查账，再考虑继续。

## 自测、面试与交付

- **L1**　快照、当前调度记录和工具回执各回答什么？
- **L2**　v1 和 v2 总计均为 20，为什么仍要校验版本？
- **L3**　删去 task、version、box 中的一项，分别验证诊断信息。
- **L4**　旧快照正确，资料库只剩 v2，该怎样处理？
- **L5**　把执行环境迁移到另一台机器，哪些内容可沿用，哪些必须重核？

[本章参考答案](../solutions/handoff.md) · [实验源码](../labs/handoff.py) · [自动测试](../tests/test_handoff.py) · [课程地图](../project/CURRICULUM.md)
