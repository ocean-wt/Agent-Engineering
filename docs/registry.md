# 35｜工具平台，能看见一个工具，就一定可以调用吗？

> 助手昨天学会了用 file 查询报告页数。今天工具升级，必须传 document。更麻烦的是，用户可能在工具列表出现之后又收回读取许可。哪一步应该停下？

先读 [第 07 章](contracts.md) 和 [第 34 章](handoff.md)。用 Python 3.10+ 标准库做一个本地双版本工具目录。你会把“有没有执行查询”和“这个结果能不能交给下一步”分开验证。

## 🟢 基础篇 · 从办事窗口认识工具目录

办事大厅的目录告诉你到哪个窗口领表。窗口可能换表格，工作人员还要重新核验证件。领到的证明也会过期。应用里的工具同样需要明确名称、参数、当前权限和返回值的适用范围。目录只能帮你找到窗口。

| 名词 | 程序中的职责 | 例子 |
| --- | --- | --- |
| 工具 Tool | 通过明确接口完成一个动作 | 读取指定文档的页数 |
| 注册 Register | 由平台把接口定义放入目录 | pages_v1 使用 file |
| 发现 Discover | 向当前任务列出适用工具 | 只向有 read 范围的任务展示 |
| 参数模式 Schema | 规定调用所需字段及类型 | pages_v2 只接受 document 字符串 |
| 适配器 Adapter | 将不同版本的参数翻译成内部操作 | 从两版请求中都取出文档编号 A |
| MCP | 让客户端与服务端按共同协议交换能力和调用结果 | 工具列表与工具调用是独立交互 |

本课只实现本地规则。完整 MCP 还会交换能力、传递结构化描述、处理协议消息和错误。这里用后缀区分工具版本是本项目的选择。协议版本与业务工具版本可以独立变化。

## 🔵 原理篇 · 调用前后各有一道检查

两个版本都查询同一份材料。只改字段名对人看起来很小，对只认识旧字段的程序却是破坏性变更。允许一个版本同时猜测两种字段，会遇到 file=A 与 document=B 同时出现的歧义。我们给两种形状分别命名，先按名字选契约，再严格核对字段。

```text
注册 → 按当前授权列出名称 → 模型提出工具名与参数
调用 → 查版本 → 复核权限 → 校验字段 → 读取资料
返回 → 核对文档编号 → 校验页数和截止时间 → 交给下游
```

设一次请求的模拟核验时刻为 t，结果有效期截止到 u。约定 t < u 才可用。t=7、u=8 时还有 1 个时间单位，t=8 已过期。若时钟单位不统一，这个比较完全失去意义。

| 故障 | 应在哪儿拒绝 | 底层读取次数 |
| --- | --- | --- |
| 已发现却已撤权 | 调用时复核 | 0 |
| v2 带了 v1 的参数 | 输入检查 | 0 |
| 请求 A 却收到 B | 返回核验 | 1 |
| A 的页数过期 | 返回核验 | 1 |

这张表说明只统计“失败了几次”不够。必须知道是否已经调用工具，才能判断成本和后续处理。

## 🟡 实践篇 · 先预测，再从仓库根目录运行

在终端逐行执行以下命令。第一条运行实验，第二条运行本章的自动测试。

```bash
python -B labs/registry.py
python -B -m unittest discover -s tests -p "test_registry.py" -v
```

程序输出如下，测试应以 `OK` 结束。

```text
['pages_v1', 'pages_v2']
schema
20
```

程序先列出两个可用工具，然后固定调用 v2。第一次沿用了 file，被参数校验拦下。第二次改用 document，同一份资料返回 20。

### 跟着行号读完整程序

对照 [实验文件](../labs/registry.py)。下面各段来自同一个文件，按行号连续阅读，运行时使用完整文件。

#### 第 1–7 行 · 描述最小契约

```python source
from dataclasses import dataclass


@dataclass(frozen=True)
class Spec:
    field: str
    scope: str
```

- **1 行**　引入数据类，避免把字段名和权限混成一个字符串。
- **4–7 行**　冻结后的 Spec 保存参数名 field 和权限 scope。这个极小的描述只适用于本课的单字段查询。

#### 第 10–17 行 · 注册并按权限发现

```python source
def register(table, name, spec):
    if name in table:
        raise ValueError("duplicate")
    table[name] = spec


def discover(table, grants):
    return sorted(name for name, spec in table.items() if spec.scope in grants)
```

- **10–13 行**　工具名是表中的唯一键，重复注册立即报错，原来的接口保留。
- **16–17 行**　遍历名称与定义。只挑出当前具备权限的项，排序让每次展示顺序稳定。

#### 第 20–30 行 · 真正调用前重做判断

```python source
def call(table, name, args, grants, fetch, now):
    if name not in table:
        raise ValueError("unknown tool")
    spec = table[name]
    if spec.scope not in grants:
        raise PermissionError("denied")
    if type(args) is not dict or set(args) != {spec.field}:
        raise ValueError("schema")
    key = args[spec.field]
    if type(key) is not str or not key.strip():
        raise ValueError("document")
```

- **20 行**　table 和 grants 由平台提供，name 和 args 是待核对的提议。fetch 是可替换的查询函数，now 是模拟核验时间。
- **21–23 行**　先查指定名称，未知版本不能猜一个近似工具代替。
- **24–25 行**　以调用时提供的当前权限为准，过期列表不能当许可。
- **26–27 行**　要求字典的键集合恰好等于唯一必填字段，少填或多填都会失败。
- **28–30 行**　从版本规定的字段取出统一编号，拒绝空白和非字符串。

#### 第 31–39 行 · 确认返回值属于这次请求

```python source
    reply = fetch(key)
    if type(reply) is not dict or reply.get("id") != key:
        raise ValueError("source")
    pages, until = reply.get("pages"), reply.get("until")
    if type(pages) is not int or pages < 1:
        raise ValueError("pages")
    if type(until) is not int or now >= until:
        raise ValueError("expired")
    return pages
```

- **31 行**　这一行才真正调用传入的查询函数。
- **32–33 行**　先确认返回的是字典，且响应编号与请求相同。编号相等只是一项一致性检查。
- **34–36 行**　读取页数和有效期，布尔值、缺失值、非正整数页数都不可用。
- **37–39 行**　截止时间必须是整数，恰好到期也要拒绝。只把核验后的页数交给调用者。

#### 第 42–55 行 · 让两个版本并存

```python source
if __name__ == "__main__":
    tools = {}
    register(tools, "pages_v1", Spec("file", "read"))
    register(tools, "pages_v2", Spec("document", "read"))
    print(discover(tools, {"read"}))

    def lookup(key):
        return {"id": key, "pages": 20, "until": 8}

    for field in ("file", "document"):
        try:
            print(call(tools, "pages_v2", {field: "A"}, {"read"}, lookup, 7))
        except ValueError as error:
            print(error)
```

- **42–46 行**　在同一目录注册两项工具，使用相同读取范围但指定不同字段。
- **48–49 行**　用本地函数返回带编号和截止时间的虚构数据。
- **51–53 行**　只改变字典键名，保持文档、版本、权限和时间不变。
- **54–55 行**　打印预期的契约错误，让第二轮继续。权限错误需单独处理。

### 项目练习 · 记录底层查询到底执行了几次

保存为 `inspect_tool.py`，在根目录执行 `python -B inspect_tool.py`。预测两个错误中哪一次已经付出了查询成本。

```python
from labs.registry import Spec, register, call

tools, calls = {}, []
register(tools, "pages_v2", Spec("document", "read"))

def fetch(key):
    calls.append(key)
    return {"id": key, "pages": 25, "until": 8}

for field, now in (("file", 7), ("document", 8), ("document", 7)):
    try:
        print(call(tools, "pages_v2", {field: "A"}, {"read"}, fetch, now))
    except ValueError as error:
        print(error, len(calls))
assert calls == ["A", "A"]
```

输出为 schema 0、expired 1、25。把最后一轮的时刻改成 8，读取总数仍为两次，但两份结果都不能进入报告。针对过期数据，重复读取同一条旧缓存没有意义，需要找到能提供新鲜数据的来源。

## 🟠 进阶篇 · 读 MCP Python SDK 的工具管理器

阅读 [FastMCP ToolManager 第 37–83 行](https://github.com/modelcontextprotocol/python-sdk/blob/ef4e167c1a677d7a6064383bf21b675e0e3d6417/src/mcp/server/fastmcp/tools/tool_manager.py#L37-L83)。get_tool 按名称取定义，list_tools 返回注册项。add_tool 从函数构造描述，发现同名项时可记录警告并返回已有对象。call_tool 根据名字查找，再交给 tool.run。仅凭这里的列表逻辑不能推断应用已经按租户和资源完成授权。

这个实现和练习对重名的选择不同。练习直接报错，让升级误用同名时立即暴露。集成实际 SDK 时应检查注册结果，避免以为新版已覆盖旧定义。调试可用 `python -B -m pdb labs/registry.py`，输入 `b 31`、`c`、`p (name, args, key)`。先看到 schema，第一次停下时已经是 document=A。用 `q` 退出。

排错顺序是先看实际发现的版本，再看请求字段名、调用时的授权决定、适配器调用次数和结果有效期。不要把完整用户材料或凭据写入错误信息。

## 🔴 架构篇 · 怎样安全地切换两个版本

工具平台负责接入与契约，运行框架负责调度和记录，授权服务提供当前资源范围。实际部署时查询函数应由受信注册记录绑定，不能让模型指定代码。还要核对用户有权访问哪一份文档。实验里的 read 只是一个演示范围，固定 now 也忽略了网络耗时。真实系统应在收到结果后重新取可信时刻，必要时在使用前再次核对。

假设每分钟有 1000 次提议，8% 仍使用旧字段。若直接移除旧版，每分钟约有 80 次需要重新处理。可以先并行注册两版，按调用方统计旧版占比，逐步迁移。若发生不兼容，恢复旧版发现配置并让客户端刷新目录，继续拒绝错误字段。调用具有外部效果的工具时，未知结果要按 [第 18 章](history.md) 先核对，不能换个版本直接再做一次。

## 自测、面试与交付

- **L1**　注册、发现和调用分别由谁决定？
- **L2**　截止时刻为 8，核验时刻 7、8、9 各有什么结果？
- **L3**　让 v1 和 v2 使用同一个查询函数，证明输入转换一致。
- **L4**　发现时有 read，调用时已撤销，怎样证明读取没有发生？
- **L5**　字段从 file 改为 document，如何让旧客户端继续工作并收集下线证据？

[本章参考答案](../solutions/registry.md) · [实验源码](../labs/registry.py) · [自动测试](../tests/test_registry.py) · [课程地图](../project/CURRICULUM.md)
