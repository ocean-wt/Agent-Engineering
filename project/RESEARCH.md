# Phase 0 · 为什么选这六份资料

调研问题是如何让第一次写 Python 的人，先重现一次失败，再读懂成熟实现。检索 GitHub 的 `agent course language:python`、`langgraph in:name` 与沙箱相关项目，随后直接核对六个官方仓库的默认分支、归档标志、许可元数据和下列文件。查询时六者均未归档。以下链接固定到阅读时的提交，便于复查，不能据此推断此后的维护或兼容性。

| 读物与版本入口 | 读到的机制 | 取舍与实验 |
| --- | --- | --- |
| [Microsoft AI Agents for Beginners](https://github.com/microsoft/ai-agents-for-beginners/blob/f0de570ad689264df1af32b379bc1c1fce498363/README.md) · MIT | 设计模式、工具使用、规划分课，适合先认识概念 | 借鉴分课顺序，用同一份资料任务贯穿三课以减少切换环境的负担 |
| [smolagents](https://github.com/huggingface/smolagents/blob/e31bf18292d54d7708759a6b026f88f7cf06b6cc/src/smolagents/agents.py#L542-L614) · Apache-2.0 | 生成器逐步产出事件，区分最终答案与步数耗尽 | 选择其循环做源码入口。初学实验用可替换的模拟策略固定输出，不需要模型服务 |
| [LangGraph SQLite Saver](https://github.com/langchain-ai/langgraph/blob/72319860b86fce92239489bb278d7f775cb6d9af/libs/checkpoint-sqlite/langgraph/checkpoint/sqlite/__init__.py#L400-L484) · MIT | 按会话、命名空间、版本存取检查点和待处理写入 | 聚焦持久化边界。先用 SQLite 单事务演示本地效果，再辨别外部系统的差异 |
| [Temporal Python SDK](https://github.com/temporalio/sdk-python/blob/0d5b2307c06bba97aa0ddb9e1a42950ceca00062/README.md) · MIT | 工作流回放要求编排逻辑确定，外部活动单独调度 | 跨服务等待值得研究。单表草稿实验无需部署调度服务，迁移时须先证明回放兼容 |
| [Docker SDK for Python](https://github.com/docker/docker-py/blob/5eb575b01de0dee1e72294b4f70e02056eef331c/docker/models/containers.py#L868-L912) · Apache-2.0 | 创建、拉取、启动、等待和移除是不同步骤 | 对照本地子进程与容器生命周期，第二条路径要求本地已有镜像，避免隐式下载 |
| [OpenSandbox](https://github.com/alibaba/OpenSandbox/blob/7dcae998717577737933d923568f128adea4dc2e/README.md) · Apache-2.0 | 统一生命周期接口，运行后端、热池和暂停策略可以变化 | 适合研究规模化供给，代价是引入池内残留、租约和资源回收问题。上游基准不代表本机 |

## 怎样复核

在 GitHub 打开上面的固定链接，显示行号，按课文中的变量名逐项跟踪。需要本地阅读时仅在下载目录获取对应提交，不把上游仓库装进教材。这里实查的是源文件与文档。没有安装或声称跑过上述框架。许可证来自项目级元数据，复制具体文件前仍需检查文件头和子目录许可。

深入研读位置分别在 [循环](../docs/loop.md)、[恢复](../docs/recovery.md)、[沙箱](../docs/sandbox.md)的进阶篇。后续同类项目先比较最小工作负载、上游支持周期、可调试性与撤回成本，再决定是否替换。

## 试读反馈后的教学方法调研

为解决“看懂示例却不能独立复现”的问题，追加核对了两份 GitHub 教学项目。原有六份资料仍作为工程实现参照。

- [futurecoder 的课程说明](https://github.com/alexmojaki/futurecoder/blob/def491c2a348371f56249d05c64e0cf70f33ac2b/README.md)让零基础学习者在阅读中实际运行程序。这里保留预测与验证的顺序，让手机用户先看回放，再到自己的电脑验证真实的文件和进程行为。
- [Exercism Python 的 two-fer 练习](https://github.com/exercism/python/tree/619ef744f099b5ca08997c3e7f341746177ac3f7/exercises/practice/two-fer)将实现与测试文件分开。样章在已有测试之外增加独立的题解核对程序，让读者能看见每个断言所对应的业务事实。

本次只阅读公开说明和目录结构，未运行这两个平台或引入其运行环境。保留本地标准库实验，可以在断网时操作真实 SQLite 和子进程。
