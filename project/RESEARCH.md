# 源码研究与开源方案选型

调研问题是如何让第一次写 Python 的人，先重现一次失败，再读懂成熟实现。检索 GitHub 的 `agent course language:python`、`langgraph in:name` 与沙箱相关项目，随后直接核对六个官方仓库的默认分支、归档标志、许可元数据和下列文件。查询时六者均未归档。以下链接固定到阅读时的提交，便于复查，不能据此推断此后的维护或兼容性。

| 读物与版本入口 | 读到的机制 | 取舍与实验 |
| --- | --- | --- |
| [Microsoft AI Agents for Beginners](https://github.com/microsoft/ai-agents-for-beginners/blob/f0de570ad689264df1af32b379bc1c1fce498363/README.md) · MIT | 设计模式、工具使用、规划分课，适合先认识概念 | 借鉴分课顺序，用同一份资料任务贯穿三课以减少切换环境的负担 |
| [smolagents](https://github.com/huggingface/smolagents/blob/e31bf18292d54d7708759a6b026f88f7cf06b6cc/src/smolagents/agents.py#L542-L614) · Apache-2.0 | 生成器逐步产出事件，区分最终答案与步数耗尽 | 选择其循环做源码入口。初学实验用可替换的模拟策略固定输出，不需要模型服务 |
| [LangGraph SQLite Saver](https://github.com/langchain-ai/langgraph/blob/72319860b86fce92239489bb278d7f775cb6d9af/libs/checkpoint-sqlite/langgraph/checkpoint/sqlite/__init__.py#L400-L484) · MIT | 按会话、命名空间、版本存取检查点和待处理写入 | 聚焦持久化边界。先用 SQLite 单事务演示本地效果，再辨别外部系统的差异 |
| [Temporal Python SDK](https://github.com/temporalio/sdk-python/blob/0d5b2307c06bba97aa0ddb9e1a42950ceca00062/README.md) · MIT | 工作流回放要求编排逻辑确定，外部活动单独调度 | 跨服务等待值得研究。单表草稿实验无需部署调度服务，迁移时须先证明回放兼容 |
| [Docker SDK for Python](https://github.com/docker/docker-py/blob/5eb575b01de0dee1e72294b4f70e02056eef331c/docker/models/containers.py#L868-L912) · Apache-2.0 | 创建、拉取、启动、等待和移除是不同步骤 | 对照本地子进程与容器生命周期，第二条路径要求本地已有镜像，避免隐式下载 |
| [OpenSandbox](https://github.com/alibaba/OpenSandbox/blob/7dcae998717577737933d923568f128adea4dc2e/README.md) · Apache-2.0 | 统一生命周期接口，运行后端、热池和暂停策略可以变化 | 适合研究规模化供给，代价是引入池内残留、租约和资源回收问题。上游基准不代表本机 |

## Phase 5 第 1 批

本批在 GitHub 检索 Python 入门课程与 Agent 设计模式。微软的 [Python 入门材料](https://github.com/microsoft/c9-python-getting-started/blob/a74d0ea8451a9709dcebbb29ae931a9cb82fc695/README.md)明确假设读者有其他编程语言经验，因此保留短实验的写法，在课前增加终端、数据类型和路径操作。优先使用现有实现，把时间花在解释输入、输出和故障上。

| 课 | 实际阅读的实现 | 复用与验证边界 |
| --- | --- | --- |
| 00–02 | CPython 3.12.7 [进程](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Lib/subprocess.py#L541-L573)、[路径](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Lib/pathlib.py#L1022-L1052)、[求和](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Python/bltinmodule.c#L2492-L2542) | 实测本地 Python，两目录、两个进程、两种值类型。Linux 命令作为跨平台阅读材料 |
| 15 | [graphlib](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Lib/graphlib.py#L86-L130) | 直接复用标准库拓扑排序，加业务名称检查。图预演不启动 Worker |
| 32 | [Temporal 历史回放器](https://github.com/temporalio/sdk-python/blob/0d5b2307c06bba97aa0ddb9e1a42950ceca00062/temporalio/worker/_replayer.py#L370-L401) | 上游只静态跟读，本地用 SQLite 逐条接收并验证顺序 |
| 48 | [Playwright Python v1.55.0](https://github.com/microsoft/playwright-python/blob/4a03d717fa82f1daed6d5f1dab505e8cd06aa8f2/playwright/_impl/_browser.py#L218-L230) | 直接使用客户端和本地 Edge，虚构页面由测试夹具提供。未使用线上账户或云端平台 |

## 怎样复核

在 GitHub 打开上面的固定链接，显示行号，按课文中的变量名逐项跟踪。需要本地阅读时仅在下载目录获取对应提交，不把上游仓库装进教材。这里实查的是源文件与文档。没有安装或声称跑过上述框架。许可证来自项目级元数据，复制具体文件前仍需检查文件头和子目录许可。

深入研读位置分别在 [循环](../docs/loop.md)、[恢复](../docs/recovery.md)、[沙箱](../docs/sandbox.md)的进阶篇。后续同类项目先比较最小工作负载、上游支持周期、可调试性与撤回成本，再决定是否替换。

## 试读反馈后的教学方法调研

为解决“看懂示例却不能独立复现”的问题，追加核对了两份 GitHub 教学项目。原有六份资料仍作为工程实现参照。

- [futurecoder 的课程说明](https://github.com/alexmojaki/futurecoder/blob/def491c2a348371f56249d05c64e0cf70f33ac2b/README.md)让零基础学习者在阅读中实际运行程序。这里保留预测与验证的顺序，让手机用户先看回放，再到自己的电脑验证真实的文件和进程行为。
- [Exercism Python 的 two-fer 练习](https://github.com/exercism/python/tree/619ef744f099b5ca08997c3e7f341746177ac3f7/exercises/practice/two-fer)将实现与测试文件分开。样章在已有测试之外增加独立的题解核对程序，让读者能看见每个断言所对应的业务事实。

本次只阅读公开说明和目录结构，未运行这两个平台或引入其运行环境。保留本地标准库实验，可以在断网时操作真实 SQLite 和子进程。

## 代码阅读体验

在 GitHub 检索并比较了 [Pygments](https://github.com/pygments/pygments/tree/cfca62e6e95136e48a255e8cbffb0bbe1d98456c) 和 [Shiki](https://github.com/shikijs/shiki)。现有站点用 Python 构建，因此采用 Pygments 2.19.2 在构建期标注词法类型，保留原文、行号与离线复制。读者浏览时无需加载第三方脚本。

配色参照 VS Code 的 [Dark 基础色](https://github.com/microsoft/vscode/blob/19202fa5a840df09446f3f1804fb5ecf3e6a9d9e/extensions/theme-defaults/themes/dark_vs.json)和 [Dark+ 扩展色](https://github.com/microsoft/vscode/blob/19202fa5a840df09446f3f1804fb5ecf3e6a9d9e/extensions/theme-defaults/themes/dark_plus.json)。代码区使用 `#1E1E1E` 和 `#D4D4D4`，词法着色与编辑器的语言服务可能有差异。

## Phase 5 第二批 · 版本、队列与执行边界

本批在 GitHub 检索了 Worktree 管理、任务队列、租约和移动自动化实现。读者需要能在本机观察状态如何变化。下面区分亲手运行的组件和只做源码对照的项目。

| 问题 | 参考实现与选择 | 怎样核对 |
| --- | --- | --- |
| 第 03 章如何保存三个版本 | [Worktrunk](https://github.com/max-sixty/worktrunk) 能简化工作树管理。为让读者看到分支与暂存区的关系，直接调用 [Git 2.53.0](https://github.com/git/git/blob/67ad42147a7acc2af6074753ebd03d904476118f/builtin/worktree.c#L506-L532) | 临时仓库真实提交，分别用 git show 读取三个分支。另以工作树练习观察独立的修改 |
| 第 04、05、16 章如何观察排队和并发 | 比较 [MRQ](https://github.com/pricingassistant/mrq) 和标准库。单机实验复用 CPython 3.12.7 的 [deque](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Modules/_collectionsmodule.c#L259-L291)、[asyncio](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Lib/asyncio/tasks.py#L653-L667) 和 heapq，省去外部队列服务 | 真实运行去重与协程取消。参照[优先队列](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Lib/asyncio/queues.py#L218-L231)，用虚拟时间比较两种调度策略 |
| 第 33 章租约能保证什么 | [client-go v0.32.0](https://github.com/kubernetes/client-go/blob/0d554618e21a4605cafd4264a685b916d2c024e9/tools/leaderelection/leaderelection.go#L17-L27) 说明了选主与阻止旧持有者写入之间的差距 | 静态阅读选主实现，在单进程模型里增加代次检查。未启动 Kubernetes 或并发数据库事务 |
| 第 49 章如何定位输入目标 | [Appium](https://github.com/appium/appium) 的 [Python 客户端](https://github.com/appium/python-client/blob/cb98fffbdaf1cd987df2dc7077323cffe59d7b56/appium/webdriver/extensions/context.py#L23-L62) 提供上下文读写接口 | 静态阅读接口，用虚构界面快照额外核对窗口、焦点和确认。没有连接手机或向桌面发送按键 |

## Phase 5 第三批 · 请求、回执与执行边界

在 GitHub 检索了 HTTPX、python-jsonschema、SQLite、AutoGen、LangGraph 和 Docker SDK。选择能让初学者看到每一步状态变化的接口。正文链接固定到本次跟读的源码提交，库的本机执行版本与阅读版本分别记录。

| 章节 | 复用与源码入口 | 验证范围 |
| --- | --- | --- |
| 06 | [HTTPX](https://github.com/encode/httpx) 支持同步和异步客户端。为了直接看到空响应行怎样变成异常，本课用 [CPython 3.12.7 的 http.client](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Lib/http/client.py#L291-L307) 和 http.server | 本机回环地址实际发送 POST，观察登记前后断开和读取超时。保存动作只写内存 |
| 07 | [python-jsonschema 的 properties 和 required](https://github.com/python-jsonschema/jsonschema/blob/78968204376ecb3a0bf2fc42d08aecfd275729e0/jsonschema/_keywords.py#L302-L321) 分别处理已有属性和缺失字段。基础实验保留显式检查，演示重复键和业务归属 | 标准库实验外，用 PyYAML 6.0.3、jsonschema 4.23.0 对照类型和结构。源码阅读固定在链接所示提交 |
| 08 | 复用 [SQLite](https://github.com/sqlite/sqlite) 和 Python 标准库，跟读 [连接退出的提交与回滚分支](https://github.com/python/cpython/blob/0b05ead877f909b7efe712db758012d9dbece7ce/Modules/_sqlite/connection.c#L2325-L2355) | 内存库注入异常、约束冲突，临时文件库关闭后重新打开 |
| 17 | [AutoGen 的轮转管理器](https://github.com/microsoft/autogen/blob/8390985108cb1e3881f5f7297765758d8ad2540c/python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_round_robin_group_chat.py#L58-L82) 保存下一位发言人的下标。业务复核还要检查说话者、版本和分歧 | 固定函数模拟角色，仅生成提交意图，不调用模型 |
| 34 | [LangGraph 的 SQLite 检查点查询](https://github.com/langchain-ai/langgraph/blob/72319860b86fce92239489bb278d7f775cb6d9af/libs/checkpoint-sqlite/langgraph/checkpoint/sqlite/__init__.py#L245-L263) 区分指定 ID 与获取最新记录 | 用 JSON 和字典重建输入引用、比对工具回执，未启动 LangGraph 服务 |
| 50 | [Docker SDK 的 Mount](https://github.com/docker/docker-py/blob/5eb575b01de0dee1e72294b4f70e02056eef331c/docker/types/services.py#L254-L275) 分别声明来源、目标、类型和只读属性 | 临时文件真实读写，受信函数判断动作。没有部署挂载、容器或真实网络出口规则 |

## Phase 5 第四批 · 模型计算与任务恢复

在 GitHub 检索 Docker SDK、Hugging Face Tokenizers、PyTorch、Temporal、MCP Python SDK 和 Firecracker。分词与注意力可以用很小的本地输入逐项核对。运行环境和编排框架涉及额外服务或特定宿主机，选取对应源码讲解边界，用独立实验验证可复算的部分。

| 章节 | 固定源码与选择理由 | 本机验证 |
| --- | --- | --- |
| 09 | [Docker SDK 的 run](https://github.com/docker/docker-py/blob/5eb575b01de0dee1e72294b4f70e02056eef331c/docker/models/containers.py#L876-L897) 把创建、拉取和启动拆开，便于理解为什么重建会换掉私有层 | 字典模拟可写层与挂载遮蔽，未启动容器 |
| 10 | [Tokenizers 0.21.4 的 BPE 合并](https://github.com/huggingface/tokenizers/blob/e892882fd4608b468dcf9dc33ea95283882b8e6d/tokenizers/src/models/bpe/word.rs#L162-L210) 暴露候选位置、次序和失效判断 | 用 tokenizers 0.21.4 在本地构造四项词表，核对三条输入各两种切分的编号 |
| 11 | [PyTorch 2.6.0 的 SDPA 等价实现](https://github.com/pytorch/pytorch/blob/1eba9b3aa3c43f86f4a2c807ac8e12c4a7767340/torch/nn/functional.py#L5732-L5757) 能逐行对照缩放、遮罩与加权 | 用 PyTorch 2.6.0 CPU 双精度比较两种遮罩结果，未训练或加载语言模型 |
| 18 | [Temporal Python SDK 的重放入口](https://github.com/temporalio/sdk-python/blob/0d5b2307c06bba97aa0ddb9e1a42950ceca00062/temporalio/worker/_replayer.py#L126-L152) 区分历史输入、重放结果和失败处理 | JSON 日志重放，模拟外部查账结论，未启动 Temporal 服务 |
| 35 | [MCP Python SDK 1.12.4 的 ToolManager](https://github.com/modelcontextprotocol/python-sdk/blob/ef4e167c1a677d7a6064383bf21b675e0e3d6417/src/mcp/server/fastmcp/tools/tool_manager.py#L37-L83) 展示注册、重名处理、发现和调用链 | 本地双版本工具目录，核对拒绝条件与实际调用次数，未进行 MCP 协议互通测试 |
| 51 | [Firecracker 1.12.0 的启动入口](https://github.com/firecracker-microvm/firecracker/blob/15e7490687368f20b572fe045fe377df3df54f32/src/vmm/src/builder.rs#L353-L366) 分开构建与恢复 vCPU，应用就绪还需单独探测 | 用假设时长计算依赖图，不代表 Firecracker 性能实测 |

## Phase 5 第五批 · 检索、生成与上下文工程

在 GitHub 检索 FAISS、llama.cpp、smolagents、tiktoken、Ollama 和 OpenSandbox。优先复用可以本机独立核对的检索和分词组件。需要模型服务或沙箱运行时的部分，通过固定版本源码解释接口语义，再用可控样本重放故障。

| 章节 | 固定源码与选择依据 | 验证范围 |
| --- | --- | --- |
| 12 | [FAISS 1.10.0 的 IndexFlat 搜索](https://github.com/facebookresearch/faiss/blob/189a9d4461233de798c2eb17fb6d354ceda542e6/faiss/IndexFlat.cpp#L26-L42) 能对比内积与平方距离分支，适合建立精确排序参照 | faiss-cpu 1.10.0 和 NumPy 1.26.4 验证两条人工查询的前三个编号及分数，不涉及训练嵌入模型 |
| 13 | [llama.cpp 的聊天流终止块](https://github.com/ggml-org/llama.cpp/blob/2836c22f36f803f83b7bf6804f52f3d8ace96562/tools/server/server-task.cpp#L603-L635) 区分内容增量、长度截断与其他停止原因 | 用简化 JSON 行协议回放任意字节切分、终止消息缺失与格式错误，时间为模拟值 |
| 19 | [smolagents 的消息组装](https://github.com/huggingface/smolagents/blob/e31bf18292d54d7708759a6b026f88f7cf06b6cc/src/smolagents/agents.py#L760-L772) 展示系统提示和各记忆步骤怎样进入列表 | 用内部消息记录保留规则、任务和证据来源，检查遗漏与重复标识 |
| 20 | [tiktoken 0.12.0 的普通文本编码](https://github.com/openai/tiktoken/blob/97e49cbadd500b5cc9dbb51a486f0b42e6701bee/tiktoken/core.py#L63-L77) 适合对比字符预算和模型分词预算 | 用 cl100k_base 复算原文、最近优先和先保约束三份文字，不含聊天模板 |
| 36 | [Ollama 0.6.5 的 GenerateResponse](https://github.com/ollama/ollama/blob/0f3f9e353df96d4cfc40ac19114c782a57fe30f5/api/types.go#L440-L461) 与 [ChatResponse](https://github.com/ollama/ollama/blob/0f3f9e353df96d4cfc40ac19114c782a57fe30f5/api/types.go#L190-L208) 有不同正文字段 | 模拟源与本地构造的 generate 字典对齐，未运行 Ollama 或调用云端模型 |
| 52 | [OpenSandbox 同步池](https://github.com/opensandbox-group/OpenSandbox/blob/7dcae998717577737933d923568f128adea4dc2e/sdks/sandbox/python/src/opensandbox/sync/pool.py#L265-L316) 展示生命周期与空闲领取检查，[空池分支](https://github.com/opensandbox-group/OpenSandbox/blob/7dcae998717577737933d923568f128adea4dc2e/sdks/sandbox/python/src/opensandbox/sync/pool.py#L463-L486) 展示创建或报错的取舍 | 用独立字典模拟基线复制和一次性发放，未验证容器清理、快照恢复与实际冷暖延迟 |

## Phase 5 第六批 · 从证据选择到故障恢复

在 GitHub 核对 Qdrant Client、Mem0、LiteLLM、HTTPX 和 Temporal Python SDK 的固定提交。检索融合与 HTTP 客户端有独立的本地入口，适合与手写程序对照。涉及授权、网关和分布式调度的部分保留可控输入，并单独检验本地数据库的更新条件。

| 章节 | 固定源码与选择依据 | 验证范围 |
| --- | --- | --- |
| 21 | [Qdrant Client 1.13.3 的排名融合](https://github.com/qdrant/qdrant-client/blob/eaee466fca445acff9b54e555b4fce3ef2a0f108/qdrant_client/hybrid/fusion.py#L4-L29) 可核对从零计数的位置、常数与分数累加 | 实际对照两个榜单的编号和分数，未运行向量数据库或生成模型 |
| 22 | [Mem0 的消息转换](https://github.com/mem0ai/mem0/blob/ed5a1e9fc68fcd7671a70c33a540d24573755449/mem0/memory/main.py#L315-L334) 可定位角色、来源元数据与写入前的边界 | 本地验证确认快照、作用域和重复投递，未连接 Mem0 |
| 37 | [LiteLLM 回退检查参数](https://github.com/BerriAI/litellm/blob/478ea068cb8f76638dd454ae6c33044add500e98/litellm/router.py#L171-L175) 区分访问、预算与限流检查 | 以假设报价和时限测试本地选择，未部署网关 |
| 38 | [HTTPX 0.28.1 模拟传输](https://github.com/encode/httpx/blob/26d48e0634e6ee9cdc0533996db289ce4b430177/httpx/_transports/mock.py#L19-L27) 能保留请求构造与响应解析 | 实际调用 MockTransport，注入字符串页数和读取超时，无外部写入 |
| 53 | [HTTPX 超时配置](https://github.com/encode/httpx/blob/26d48e0634e6ee9cdc0533996db289ce4b430177/httpx/_config.py#L111-L130) 明确不同阶段怎样继承默认值 | 实测四项配置，退避与 P95 使用教学样本 |
| 54 | [Temporal Python SDK 心跳队列](https://github.com/temporalio/sdk-python/blob/3901cb708025296c5aed35ea28550501d3f08899/temporalio/worker/_activity.py#L242-L256) 展示只取最后一份进度的分支 | 两个 SQLite 连接按序接手，并另测关闭重开。未运行 Temporal 集群或多机竞争 |
