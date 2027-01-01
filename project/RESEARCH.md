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
