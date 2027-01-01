# Phase 5 · 第 6 批发布与后续工作

用户已验收第三轮样章（234b494），批准正式启动 Phase 5。教材沿用已验收的五层阅读、逐行源码、故障对照、架构推导、独立题解和 Dark+ 风格。阶段进行中，当前 39 章有正文，29 章是计划。

## 从哪里开始学

| 路线 | 已发布 | 要交出的学习证据 |
| --- | --- | --- |
| 零基础 | [00](../docs/process.md) → [01](../docs/paths.md) → [02](../docs/records.md) | 能说清输出与文件的区别，切换目录定位资料，将文字 12 和 8 验证后相加得到 20 |
| 工程基础 | [03](../docs/versions.md) → [04](../docs/backlog.md) → [05](../docs/concurrency.md) | 读出三个提交版本，跟踪队列中的重试，解释取消与清理顺序 |
| 数据交接 | [06](../docs/http_api.md) → [07](../docs/contracts.md) → [08](../docs/transactions.md) | 从断连的两种后果追到字段校验、唯一约束及事务回滚 |
| 环境与模型 | [09](../docs/layers.md) → [10](../docs/tokens.md) → [11](../docs/attention.md) | 画出存储与内核共享关系，计算输出余量，手算两行因果注意力 |
| 检索与生成 | [12](../docs/vectors.md) → [13](../docs/stream.md) | 比较两条查询的精确排序，识别半个汉字、第一段输出和流终止 |
| 报告助手 | [14](../docs/loop.md) → [31](../docs/recovery.md) → [47](../docs/sandbox.md) | 能在中断后复用草稿，核对生成结果，详见[成品](../report_demo.py) |
| 引擎 | [15](../docs/planning.md) → [16](../docs/scheduler.md) → [17](../docs/team.md) → [18](../docs/history.md) | 安排依赖和并发，汇合复核意见，重放中断历史并判断何时查账 |
| 上下文 | [19](../docs/assembly.md) → [20](../docs/compression.md) | 标明来源和遗漏，重算约束召回率和实际 token 预算 |
| 平台 | [32](../docs/events.md) → [33](../docs/leases.md) → [34](../docs/handoff.md) → [35](../docs/registry.md) → [36](../docs/adapters.md) | 重放事件、拒绝旧票、恢复资料，核对工具回执与模型停止原因 |
| 基建 | [48](../docs/contexts.md) → [49](../docs/focus.md) → [50](../docs/access.md) → [51](../docs/boot.md) → [52](../docs/pool.md) | 检查输入目标与文件权限，计算冷暖启动差异，验证模拟沙箱交接 |

## 第六批练习入口

| 路线 | 章节 | 验收动作 |
| --- | --- | --- |
| 引擎 | [21](../docs/rerank.md) → [22](../docs/memory.md) | 复核引用的生效日期，改变候选来源并验证旧确认失效 |
| 平台 | [37](../docs/routing.md) → [38](../docs/receipts.md) | 预算不足时停止派发，分别处理脏数据、过期和超时 |
| 基建 | [53](../docs/retry.md) → [54](../docs/checkpoint.md) | 算出重试总耗时，关闭再打开 SQLite 文件，从旧步骤接手 |

## 批次与工程边界

- [Phase 0 研究](RESEARCH.md)、[Phase 1 架构契约](ARCHITECTURE.md)、[Phase 2 地图](CURRICULUM.md)、[Phase 3–4 修订](CHANGELOG.md) 保留为决策依据。
- 第 1 批完成基础三章，三条工作树各交付一个可独立运行的工程组件。任务图负责预演，事件模块负责重放，浏览器模块负责临时上下文。三者尚未组成生产运行时。
- 第 2 批新增 03–05、16、33、49。用本地 Git 验证三个版本，用 Python 记录队列与协程事件。16、33 采用虚拟时间，49 只模拟界面变化。三条工程线仍按各自职责独立运行。
- 第 3 批新增 06–08、17、34、50。实测 HTTP 回环请求、Schema 对照、SQLite 事务和临时文件读写。角色、环境标识和网络策略是教学模型，未接入真实模型或容器服务。
- 第 4 批新增 09–11、18、35、51。用 Tokenizers 和 PyTorch CPU 分别核对词表与单头注意力。容器存储、虚拟机时间线和远端查账均用教学模型，工具版本实验使用本地函数。
- 第 5 批新增 12、13、19、20、36、52。用 FAISS 复核排序，使用 tiktoken 重算压缩文本。模型流和适配器使用本地样本，沙箱回收仅用字典模拟。
- 第 6 批新增 21、22、37、38、53、54。实际验证 Qdrant 排名融合、HTTPX 模拟传输和超时字段、SQLite 条件更新。记忆授权、模型可用性及时间均为实验输入。
- 下一批候选为 23 记忆召回与纠错、24 Tool 与 Schema、39 长期记忆生命周期、40 评测 Case 库、55 记忆基础服务、56 并发与资源调度。按实际依赖调整顺序。Phase 5 常规扩写已经获准，无需再次验收模板。

## 跨会话接续

阅读[项目状态](../state/project-state.yaml)、[逐章状态](../state/curriculum-state.yaml)、[验证证据](../state/verification.yaml)。用 git worktree list、各树 git status -sb 和 git log 核对现场。共享基础章与站点由主仓库承接，三条工程线各自在对应目录开发并验证。按[验收清单](QUALITY-GATES.md)合入 main，复测网页和实验后发布。没有配置后台定时任务。

真实模型、云浏览器服务、Linux 实机命令和多机负载没有测试。本机缺少 Docker，47 章的可选容器实验保留待验证。
