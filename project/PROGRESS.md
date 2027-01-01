# 进度与接续

当前交付为 Phase 0–3 评审版，下一步为 Phase 4 用户验收。三篇正文均为待评审，其他 65 章仍处于规划阶段。尚未获准批量扩写。

| 阶段 | 已交付 | 复核入口 |
| --- | --- | --- |
| 0 | GitHub 检索、固定版本、选型和限制 | [来源](RESEARCH.md) |
| 1 | 一个仓库、三棵独立工作树、模块边界和状态记录 | [架构](ARCHITECTURE.md) · [决策](DECISIONS.md) |
| 2 | 五卷 00–67 章、学习目标、练习与验收 | [课程地图](CURRICULUM.md) · [逐章状态](../state/curriculum-state.yaml) |
| 3 | 14、31、47 三篇，含独立程序、自动测试、题解、离线和在线试读 | [核验记录](../state/verification.yaml) · [验收清单](QUALITY-GATES.md) |

## 下一次如何接着做

先看[总状态](../state/project-state.yaml)和[变更记录](CHANGELOG.md)，再用 `git worktree list`、`git status -sb` 和 `git log -5 --oneline` 核对现场。主仓库负责集成，专题树负责对应正文、题解、测试和程序。功能分支只在本地维护。收到反馈后记录原文位置与可复现问题，修改关联专题，按验收清单复测。未经确认不进入 Phase 5。

当前缺口为可选的 Linux Docker 实验尚未实测。模拟策略不能评估真实模型的正确率。三课以固定样例交接，没有部署跨服务系统。
