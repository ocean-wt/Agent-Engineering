# Agent Engineering：从零基础到个人智能体系统架构师

*Agent Engineering: From First Principles to Production-Grade Personal Agents*

[进入试读站](https://ocean-wt.github.io/Agent-Engineering/) · [五卷课程地图](project/CURRICULUM.md) · [学习与验收标准](project/TEACHING-STANDARD.md) · [本次交付进度](project/PROGRESS.md)

个人智能体（Personal Agent，简称 PA）收到一个任务，要核对两份报告、保存草稿、生成预览。它说“共 20 页”时，你能证明两份都查过吗？如果电脑在保存时突然退出，重新点一次会多出一份草稿吗？

这三个实验用同一份虚构资料，逐步回答上面的问题。每一课先从不可绕开的事实推导设计，再主动制造一次失败，最后对照真实框架源码。**本次是 Phase 0–3 评审版。全书规划 68 章，已有 3 篇完整样章，其余 65 章只有课程计划。**

**自学版第 3 次试读**　第一次接触编程可以从[打开终端](https://ocean-wt.github.io/Agent-Engineering/loop.html#part1)开始。三篇正文按实验文件的真实行号逐段讲解。遇到一段读不懂的代码，先看下面对应行号的说明，再回到完整程序确认它前后的状态。题解都附有一份能直接运行的核对程序。

## 从这里开始

| 顺序 | 先看正文 | 亲手验证 | 做完再看 |
| --- | --- | --- | --- |
| 1 | [14 · 助手凭什么说自己做完了](docs/loop.md) | [把决策预算从 3 改成 2](labs/loop.py)，看它能否提交 | [题解](solutions/loop.md) |
| 2 | [31 · 程序崩溃后，怎样只留一份草稿](docs/recovery.md) | [在数据库提交前后分别中断](labs/recovery.py)，比较重启结果 | [题解](solutions/recovery.md) |
| 3 | [47 · 给助手一张用完能收走的工作台](docs/sandbox.md) | [让固定程序卡住](labs/sandbox.py)，检查退出与清理 | [题解](solutions/sandbox.md) |

第一次学编程，先读三章的 🟢 基础篇和 🔵 原理篇，在网站选择场景，先猜下一步，再点按钮。已经会运行 Python，继续读 🟡 实践篇，把屏幕上的输出和预测逐项比较。做系统设计时，读 🟠 进阶篇的源码和故障分析，再用 🔴 架构篇的取舍回答 L5 题。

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
python -B labs/loop.py normal
python -B labs/loop.py normal --budget 2
python -B -m unittest discover -s tests -v
```

第一次看最后一行，应为 `done`。第二次能看到两次读取，但最后一行变成了 `limit`。这说明拿到数据和提交结果是两个动作。最后一条命令会在本地运行三组测试，全部通过时显示 `OK`。若提示找不到 labs，请检查终端所在目录。

浏览器中的交互是**模拟回放**。Python 实验使用固定策略、本机 SQLite 和可信子进程，三个脚本可独立运行。第 47 章的可选 Docker 实验另需本地镜像。临时目录不能隔离不可信代码。请勿将任意外部程序放入该实验。

## 离线读与进一步研究

下载并解压仓库后，直接打开 [docs/index.html](docs/index.html) 即可离线阅读与搜索。引用的上游 GitHub 源码需联网访问。修改教材和重建网页见[建站说明](website/README.md)。

- [六个上游项目的选择与证据](project/RESEARCH.md) · [七个模块的职责与交接](project/ARCHITECTURE.md)
- [需求范围](project/REQUIREMENTS.md) · [路线图](project/ROADMAP.md) · [决策记录](project/DECISIONS.md) · [验收清单](project/QUALITY-GATES.md)

读完样章可以验证自己是否能解释和复现三类故障。评估岗位胜任力还需要独立实现、真实负载、上线维护和事故复盘等证据。
