# Phase 5 · 第 2 批发布与后续工作

用户已验收第三轮样章（234b494），批准正式启动 Phase 5。教材沿用已验收的五层阅读、逐行源码、故障对照、架构推导、独立题解和 Dark+ 风格。阶段进行中，当前 15 章有正文，53 章是计划。

## 从哪里开始学

| 路线 | 已发布 | 要交出的学习证据 |
| --- | --- | --- |
| 零基础 | [00](../docs/process.md) → [01](../docs/paths.md) → [02](../docs/records.md) | 能说清输出与文件的区别，切换目录定位资料，将文字 12 和 8 验证后相加得到 20 |
| 工程基础 | [03](../docs/versions.md) → [04](../docs/backlog.md) → [05](../docs/concurrency.md) | 读出三个提交版本，跟踪队列中的重试，解释取消与清理顺序 |
| 报告助手 | [14](../docs/loop.md) → [31](../docs/recovery.md) → [47](../docs/sandbox.md) | 能在中断后复用草稿，核对生成结果，详见[成品](../report_demo.py) |
| 引擎 | [15](../docs/planning.md) → [16](../docs/scheduler.md) | 构造任务图，计算就绪任务在不同调度策略下的等待与完工时间 |
| 平台 | [32](../docs/events.md) → [33](../docs/leases.md) | 重放乱序、重投与冲突，拒绝过期或已取消的回写 |
| 基建 | [48](../docs/contexts.md) → [49](../docs/focus.md) | 在本机验证同源存储边界与取消回收，用模拟快照识别窗口或焦点变化 |

## 批次与工程边界

- [Phase 0 研究](RESEARCH.md)、[Phase 1 架构契约](ARCHITECTURE.md)、[Phase 2 地图](CURRICULUM.md)、[Phase 3–4 修订](CHANGELOG.md) 保留为决策依据。
- 第 1 批完成基础三章，三条工作树各交付一个可独立运行的工程组件。任务图负责预演，事件模块负责重放，浏览器模块负责临时上下文。三者尚未组成生产运行时。
- 第 2 批新增 03–05、16、33、49。用本地 Git 验证三个版本，用 Python 记录队列与协程事件。16、33 采用虚拟时间，49 只模拟界面变化。三条工程线仍按各自职责独立运行。
- 下一批候选为 06–08 的网络与 API、数据契约、数据库与事务，以及 17 多 Agent 编排、34 上下文与执行交接、50 文件系统和网络。按实际依赖调整顺序。Phase 5 常规扩写已经获准，无需再次验收模板。

## 跨会话接续

阅读[项目状态](../state/project-state.yaml)、[逐章状态](../state/curriculum-state.yaml)、[验证证据](../state/verification.yaml)。用 git worktree list、各树 git status -sb 和 git log 核对现场。共享基础章与站点由主仓库承接，三条工程线各自在对应目录开发并验证。按[验收清单](QUALITY-GATES.md)合入 main，复测网页和实验后发布。没有配置后台定时任务。

真实模型、云浏览器服务、Linux 实机命令和多机负载没有测试。本机缺少 Docker，47 章的可选容器实验保留待验证。
