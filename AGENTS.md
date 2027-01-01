# 协作与恢复

在本项目工作时先读 [已批准范围](project/REQUIREMENTS.md)、[当前进度](project/PROGRESS.md)、[状态](state/project-state.yaml)。用 `git worktree list`、各目录的 `git status -sb` 和最近提交核对实际进度。记录与文件不符先查差异，保护已有变更。不要把未授权的下一阶段自动当成任务。

本机根为 `F:\workspace`。主仓库 Agent-Engineering 负责公共文档、站点和集成，PA-Agent-Core / feat/agent-core 负责引擎与任务图，PA-System-Architecture / feat/pa-platform 负责平台与事件，PA-Infrastructure / feat/agent-infra 负责执行环境与隔离。各树只改本专题。临时文件、下载、实验结果和依赖缓存统一放主仓库忽略的 .local 下。运行前将 TEMP、TMP 和工具缓存指到其中。不在 C 盘写项目内容。不要改动 AI-Infra。

先调研 GitHub，固定分析版本。按项目的教学标准和质量门禁工作。更新对应状态、实测证据、阻塞与下一步。不同专题在各自工作树测试后才集成。只向公开 main 推送核对过的内容。禁止提交秘密、真实用户资料、原始日志或第三方代码快照。付费、变更可见性、破坏性操作、重大架构变更先询问。第三轮样章已获用户验收，Phase 5 已授权。保持五层结构、逐行对应、独立题解和深灰代码主题，分批实测后发布。
