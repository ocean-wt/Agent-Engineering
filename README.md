# Agent Engineering：从零基础到个人智能体系统架构师

*Agent Engineering: From First Principles to Production-Grade Personal Agents*

[在线教材](https://ocean-wt.github.io/Agent-Engineering/) · [五卷课程地图](project/CURRICULUM.md) · [学习与验收标准](project/TEACHING-STANDARD.md) · [本次交付进度](project/PROGRESS.md)

个人智能体（Personal Agent，简称 PA）收到一个任务，要核对两份报告、保存草稿、生成预览。它说“共 20 页”时，你能证明两份都查过吗？如果电脑在保存时突然退出，重新点一次会多出一份草稿吗？

**Phase 5 第 6 批已发布。** 本批新增 6 章，累计 39 章可完整阅读。其余 29 章列在[课程地图](project/CURRICULUM.md)中，仍在规划中。

## 选择一条学习路线

| 路线 | 章节顺序 | 试着回答 |
| --- | --- | --- |
| 第一次编程 | [00 计算机和进程](docs/process.md) → [01 Linux 与路径](docs/paths.md) → [02 Python 基础](docs/records.md) | 为什么同样打印 20，只有一次能在退出后从文件中读到它？ |
| 准备工程基础 | [03 Git 与 GitHub](docs/versions.md) → [04 数据结构与算法](docs/backlog.md) → [05 并发基础](docs/concurrency.md) | 两人如何分别保存自己的版本？三份资料怎样同时等、按序交？ |
| 跟踪一次保存 | [06 网络与 API](docs/http_api.md) → [07 数据契约](docs/contracts.md) → [08 数据库与事务](docs/transactions.md) | 请求断开、输入错误或只写了一半，各该怎样恢复？ |
| 入门环境与模型 | [09 容器与虚拟化](docs/layers.md) → [10 语言模型与分词](docs/tokens.md) → [11 Transformer 与注意力](docs/attention.md) | 文件存在哪里？一句话占几个位置？每个位置能看见哪些信息？ |
| 从检索到生成 | [12 向量与检索](docs/vectors.md) → [13 模型推理与接口](docs/stream.md) | 如何确定材料排序？看到第一段文字后还要等什么？ |
| 写出报告助手 | [14 任务循环](docs/loop.md) → [31 断点恢复](docs/recovery.md) → [47 沙箱执行](docs/sandbox.md) | 保存后突然退出，怎样继续又不重复保存？ |
| 深入引擎 | [15 规划与任务图](docs/planning.md) → [16 Worker 与并发调度](docs/scheduler.md) → [17 多 Agent 编排](docs/team.md) → [18 长程状态](docs/history.md) | 多人复核后突然断线，该重试还是先查账？ |
| 组织上下文 | [19 上下文组装](docs/assembly.md) → [20 压缩与预算](docs/compression.md) | 裁剪后是否保留了必要规则、资料与来源？ |
| 检索与记忆 | [21 检索与重排](docs/rerank.md) → [22 记忆写入](docs/memory.md) | 检索第一名过期怎么办？一次性的要求可以记多久？ |
| 深入平台 | [32 会话与事件系统](docs/events.md) → [33 Worker 与工具编排](docs/leases.md) → [34 上下文与执行交接](docs/handoff.md) → [35 工具平台](docs/registry.md) → [36 模型适配器](docs/adapters.md) | 任务换人、工具升级或模型切换后，怎样检查参数、回执和结束信号？ |
| 模型和外部服务 | [37 模型路由与降级](docs/routing.md) → [38 外部服务集成](docs/receipts.md) | 私有数据可以交给谁？服务回执何时能采用？ |
| 深入基建 | [48 云端浏览器](docs/contexts.md) → [49 虚拟桌面与移动环境](docs/focus.md) → [50 文件系统和网络](docs/access.md) → [51 虚拟机与 MicroVM](docs/boot.md) → [52 沙箱池与快照](docs/pool.md) | 怎样确认环境按时就绪，并且不带上一人的资料？ |
| 可靠执行 | [53 工具可靠性](docs/retry.md) → [54 长任务与状态存储](docs/checkpoint.md) | 什么时候该停止重试？怎样防止交接后重复累加？ |

零基础先看 🟢 基础篇和 🔵 原理篇，先预测再点网页中的“下一步”。进入 🟡 实践篇运行真实程序，对照行号观察状态变化。🟠 进阶篇给出固定版本源码和故障实验，🔴 架构篇讨论成本、权限和边界。每章末尾有 L1–L5 自测和独立题解。

## 用三章做出一个报告助手

从 [核验输入](https://ocean-wt.github.io/Agent-Engineering/loop.html#project) 开始，在同一个练习文件里依次加入[断点恢复](https://ocean-wt.github.io/Agent-Engineering/recovery.html#project)和[生成预览](https://ocean-wt.github.io/Agent-Engineering/sandbox.html#project)。先让写死的 20 页触发测试失败，再跟着 B 的页数变化一路追到真实子进程。

想直接运行[项目成品](report_demo.py)，在仓库根目录逐行执行。全程使用 Python 标准库和虚构数据。

```bash
python -B report_demo.py
python -B report_demo.py
python -B -m unittest discover -s tests -p test_report.py -v
```

全新数据库第一次输出 `created PAGES=25`，第二次输出 `reused PAGES=25`。数据库保存在 `.local/artifacts/demo.sqlite`。已有同编号草稿时直接复用。[五项集成测试](tests/test_report.py)在独立临时目录里检查输入变化、失败拦截、提交后退出、草稿冲突和预览重试。

## 在电脑上跑第一课

电脑有 Python 3.10 或更新版本即可，无需账号、模型或 API 密钥。在 GitHub 选择 Code → Download ZIP，解压后进入含 README.md 的目录，在该目录打开终端。也可以用 Git 克隆本仓库。在终端逐行运行下面的命令，Linux 上可将 python 换成 python3。

```bash
python --version
python -B labs/process.py
python -B labs/paths.py
python -B labs/records.py
python -B -m unittest discover -s tests -v
```

先比较 memory 和 save 右侧是否有文件内容，再观察缺少 B 目录中的资料时为什么读到 missing。第三个脚本应先输出 20，再明确拒绝非法页数。若提示找不到 labs，请检查终端所在目录。

网页按钮展示模拟回放。全套测试中有 209 项只需 Python 标准库。第 06 章需要允许本机回环通信，第 07 章的 PyYAML 与 jsonschema 对照实验为选做。另有 3 项需要 Git 2.28+，找不到 Git 时会跳过。装好 Git 后，默认执行 212 项，跳过 5 项浏览器实测。按[第 48 章](docs/contexts.md)安装 Playwright 并显式启用本机 Edge 测试后，共运行 217 项。

第 10、11 章的选做实验分别用 Hugging Face Tokenizers 和 PyTorch 复核教学实现。只使用自定义词表和固定数字，不下载模型权重。第 12 章可用 FAISS 核对排序，第 20 章可用 tiktoken 复算预算，首次需要下载公开词表。第 13、36 章回放本地样本，第 52 章用字典模拟沙箱领取和清理。

第 21 章可用 Qdrant Client 对照融合分数，第 38、53 章可用 HTTPX 复核模拟响应与超时配置。第 22、37 章使用本地策略样本。第 54 章在临时文件中实际运行 SQLite，模拟租约时钟和接手次序。

第 09、51 章模拟存储归属与冷启动时间，第 18 章使用模拟查账结论，第 35 章调用本地查询函数。

第 48 章使用本地提供的虚构页面，不连接真实用户账户。第 16、33 章以虚拟时间推演，第 49 章用虚构界面快照模拟判断。第 17 章使用固定角色函数，第 34 章模拟交接，第 50 章实际操作临时文件，只模拟网络权限决策。第 47 章的可选 Docker 实验另需本地环境和镜像。独立工作目录不能隔离不可信代码。

## 离线读与进一步研究

下载并解压仓库后，直接打开 [docs/index.html](docs/index.html) 即可离线阅读与搜索。引用的上游 GitHub 源码需联网访问。修改教材和重建网页见[建站说明](website/README.md)。

- [上游项目的选择与证据](project/RESEARCH.md) · [七个模块的职责与交接](project/ARCHITECTURE.md)
- [需求范围](project/REQUIREMENTS.md) · [路线图](project/ROADMAP.md) · [决策记录](project/DECISIONS.md) · [验收清单](project/QUALITY-GATES.md)

学习时请保留自己的预测、失败轨迹、修改与复测记录。评估岗位胜任力还需要独立实现、真实负载、上线维护和事故复盘等证据。
