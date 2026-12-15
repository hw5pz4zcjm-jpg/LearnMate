# Codex 开工与续工指令

## 首次启动（将下文作为 Codex 第一条消息）

> 我批准按 `docs/PROJECT_SPEC.md` 开始 LearnMate 的 CH-01。先阅读根目录 `AGENTS.md`、`docs/PROJECT_SPEC.md`、`Proposal.pdf`（如果存在）及 `docs/HANDOFF.md`（如果存在）。
>
> **先只读检查**：你目前是否在 Windows 本机、`D:\LearnMate` 是否存在/可创建、磁盘剩余空间、Git/Node/Python/Docker/OpenSpec 状态；确认 Docker/WSL 大型数据是否仍放 C 盘。简洁报告异常，别清理其他项目。
>
> 环境满足后初始化仓库、OpenSpec 并确认 Codex 当前支持的提案命令。为 CH-01 生成 proposal/spec/design/tasks，展示摘要与验收测试，待我确认后再 apply。之后每次只执行一个 change，功能测试优先，不做不必要的页面动效或重构。
>
> 总预算约等于 Plus 三周可用 Codex 额度，绝不假定固定 token 数，任何外部模型 API 付费都需要我另行批准。达到实际额度限制时用 `docs/HANDOFF.md` 保存进度，然后停止等待我手动恢复。必须输出真实测试结果，不能编造评价指标。

## 每次续工

> 继续 LearnMate。先读 `AGENTS.md`、当前 `openspec/changes/<active-change>/` 和 `docs/HANDOFF.md`，验证 Git 状态与上次测试结论；不要重新规划整个项目。仅完成 HANDOFF 所列下一个最小任务，执行对应功能测试、提交小 commit、更新 HANDOFF 并报告下一步。如果上次任务已结束，就进入批准的下一 OpenSpec change。

## 额度不足时

> 暂停新功能。只做收尾：确认当前文件和未提交改动；运行有能力完成的最小测试；更新 `docs/HANDOFF.md`，记录真实状态、运行命令、未完成工作、数据状态、branch/commit SHA、模型额度实际重置时间（如用户提供），然后停止，不自动反复重试。

## 验收前

> 按 `docs/PROJECT_SPEC.md` F01–F14 执行功能验证，保存实际输出、截图和实验数据。所有失败按 blocker/P1 分类，不得声称未运行的测试通过。查看 `.gitignore`、许可证、API Key、数据来源、版本和 README；清理仅限确认无用的任务缓存，保留数据库和用户文件。若发布公开 demo，则实际访问链接并检查双语、手机布局和隐私隔离。
