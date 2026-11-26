# 便携正式发布包 Implementation Plan
> 执行方式：主会话按任务实现，不开并行编码会话；收尾一次只读审查。
**Goal:** 交付可离线启动的Windows x64发布ZIP和独立可选AI ZIP。
**Architecture:** 独立Docker Compose + Next standalone + 冻结Python环境 + 离线初始化，文件与镜像双校验。
**Tech Stack:** 既有Next.js/FastAPI/PostgreSQL；Docker/PowerShell/.NET ZIP。
**Spec:** openspec/changes/ch-05-portable-release/design.md
## Constraints
不触碰开发数据、无付费/公开部署；只绑定127.0.0.1；不打包个人数据或.env；模型固定哈希和许可；DEMO真实性；只做相关功能验证。
## Review Focus
端口冲突、首次初始化失败、重启幂等、交付遗漏缓存、容器网络与Origin地址、未校验镜像、可选AI缺失/慢推理、路径含空格。
## Tasks
- [x] 发布初始化与离线资源缺失、损坏测试通过。两个容器镜像完成生产构建。
- [x] Windows 5.1 新目录镜像加载、端口与文件校验、启动与停止通过。ZIP 和源码清单生成。
- [x] 独立数据库、课程、作答、报告、隔离、停止重启和手机浏览器验收通过。
- [x] 可选固定 CPU 模型包完成。真实计划输出 local_model，耗时 107.9 秒。
- [x] 中文说明、一次只读审查、Git 进度保存及交付记录完成。同步与归档见 OpenSpec。
