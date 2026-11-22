# LearnMate — 最终产品规格与三天实施计划（待批准）

版本 1.0 · 2026-11-23 · 依据原始 Proposal.pdf 与用户明确选择

> 这是可以交给 Codex 的执行规格，不是已经实现的系统。所有代码工作必须等用户批准。预算为 **ChatGPT Plus 约三周可用额度**，而非可预先换算的固定 token 数；ChatGPT/Codex 订阅额度和软件调用模型 API 的费用是两个不同账户/计费概念。

## 0. 不可变决策

- 名称：LearnMate；三主题 NLP：text preprocessing、text classification、model evaluation。
- 多学生学习档案 + 教师实验面板；本地开发、可公开演示。
- Next.js + TypeScript + Tailwind CSS + shadcn/ui；Notion 风格，中英文双语，移动端适配。
- Python FastAPI；多 Agent **按角色分工**，以单一受控 LangGraph 流程编排，无自由循环。
- 尽可能零 API 开销；优先可用的免费推理接口或小型本地模型，缺少可用模型时确定性 demo 模式必须运行，明确标记其为 demo。
- 题库只使用人工审核且具有固定正确答案/rubric 的数据，不允许线上自动生成并直接入正式题库。
- Windows 项目主目录 `D:\LearnMate`，有限磁盘/内存占用、Git 小提交、工作交接记录。
- 重点功能测试和可复现实验；严格保留 Proposal 的 A 直接 LLM / B RAG / C 完整 Agent 实验，但不能把缺失模型时的规则 mock 冒充 LLM 实验。

## 1. 三天范围和正式定义

### 必须完成 P0

1. 两类角色：学生、教师；演示账号可一键选择不同身份，**公开站点必须使用真正隔离的认证机制或只发布只读演示环境且禁止写入**。
2. 学生：课程主题、诊断测验、答题反馈、提示、后续练习、历史、学习进度、继续学习。
3. 教师：资料导入与索引状态、固定题库浏览、学习记录汇总、三种实验模式和真实结果下载。
4. 课程材料必须有 chunk、来源标题、章节/页码；引用能跳回实际支持的段落，不得伪造页码。
5. 多 Agent：Retriever、Grader、Diagnostician、Tutor Planner、Explainer 六个可追踪职责；其中 MCQ 判分和规则策划必须是确定性代码，只有需要语言理解的节点触发 LLM。
6. 多学生数据隔离、持久化（重启后保持）、英语/中文 UI、手机布局、错误/空状态。
7. 真实跑通固定用例、能打印 test report、评估指标分母与数据来源清楚。

### 可以降级 P1（不影响 P0）

- 复杂 PDF OCR、扫描件表格；图形知识地图；流式 token；全面注册/找回密码；社会化登录；高质量手机动画；云端长期运行；多组织租户；语音；自训练大模型；开放式无限 Agent 规划。
- 受截止时间限制，明确记录 P1 未完成而不是隐藏。

### 安全与诚实边界

- 固定题库中的答案不能出现在学生未交卷页面的网络响应或前端 bundle。
- 评测集与展示题库在题目级隔离；测试标签不进入模型输入。
- 不声称“诊断准确率”可从普通 MCQ 正确率推得。MCQ 准确率、短答评分一致性、错误标签 Macro-F1、下一步动作匹配率分别计算。
- 公开演示只放有明确许可的资料及脱敏数据；模型密钥只在服务端；管理/教师端鉴权；上传设大小/类型限制。

## 2. 数据资产：可检索来源与评测职责

| 数据资产 | 已知事实 | 使用方式 | 不能做什么 | 核查门槛 |
|---|---|---|---|---|
| [Hugging Face NLP Course](https://github.com/huggingface/course) | 免费公开课程，Apache-2.0；涵盖 tokenization、transformers、classification、evaluation 相关概念 | 核心知识库，保存原文和出处；人工将章节映射三主题 | 不当作学生误解真值集 | 校验 LICENSE、下载版本、具体章节位置 |
| [SciQ](https://huggingface.co/datasets/allenai/sciq) | 13,679 科学 MCQ，CC BY-NC 3.0 | 用作**跨领域问答/证据检索可选补充**；非商用需署名 | 不能冒称 NLP 题库；不能证明 NLP 误解诊断 | 验证许可与 split，公开演示遵守 NC 条件 |
| [ASAP-SAS](https://www.kaggle.com/competitions/asap-sas/data) | 人工打分简答语料；另有 [Hugging Face 整理版本](https://huggingface.co/datasets/nlpatunt/D_ASAP-SAS) | 独立评分组件基准；报告分数一致性与 QWK/MAE | 不是 NLP 课程错误分类真值 | 确认 Kaggle 权限/使用条件、标签尺度、拆分来源 |
| [OULAD](https://analyse.kmi.open.ac.uk/open_dataset) | 32,593 条课程注册记录，学习行为/成绩 | 研究背景或后续学习分析展示，可选 | 不能直接做概念级 NLP 诊断的训练集 | 查许可证及数据用途 |
| NLP 精编题库 | **项目自行人工制作/审核** 60–90 道，题目、选项、答案、rubric、concept_id、难度、出处 | 产品正式 MCQ 和简答题，主课程范围 | 未审核的 AI 生成题不能入库 | 至少双人抽样复核答案/引用；题目级 train/test 隔离 |
| 标注诊断集 | 目标 150–200 个作答实例，包含正确/错误/模糊、错误类型、期望下一步动作 | Full vs A/B 的教学诊断实验 | 未经真实标注不可写成已有公开 gold dataset | 标注准则、两名标注者、冲突裁决和版本锁定 |

**关于“庞大”的现实取舍**：原始海量 NLP 示例可用 [AG News](https://huggingface.co/datasets/fancyzhx/ag_news)、[IMDb](https://huggingface.co/datasets/stanfordnlp/imdb) 等作课堂任务示例和文本分类标签实验；这类数据包含分类标签，但不是学生讲解概念的错因标签。下载完整大集的收益不一定高于其磁盘成本，P0 只取经过许可验证的固定小样本并记录随机种子与哈希。产品的知识库可逐步扩充，不以 GB 数量证明教学质量。

**Day 1 强制阻断条件**：如核心 Hugging Face 课程材料不可获取或许可证无法确认，改用明确许可的公开课程文本；如诊断标注无法提供，系统先运行人工审核的少量演示样本，实验面板必须标出样本量小且不具推断价值，绝对不填造 150–200 条。

## 3. 架构与任务边界

```
Next.js  (Notion-inspired)
   │ HTTP JSON / authenticated session
FastAPI
   ├── Identity & Courses  ─────── PostgreSQL (students, sessions, attempts)
   ├── Materials ingestion ─────── Docling → chunking → pgvector
   ├── Question bank ───────────── frozen curated items and rubrics
   ├── Agent orchestration ─────── bounded LangGraph, max one repair retry
   │      retriever → grader → diagnostician → planner → explainer
   └── Evaluation runner ─────── A/B/C controlled configs + export
```

**三种可用运行模式**：`DEMO`（确定性离线，测试和展示功能，清楚标为非真实 LLM）、`LOCAL`（可选 Ollama 小模型，设备允许时启用）、`API`（配置外部模型服务密钥时启用）。**统一 `ModelGateway` 接口**，禁止 UI、Agent、评估脚本各自写模型调用代码。三种实验 A/B/C 仅能在同一种真实基础模型下公平比较；DEMO 只检验工程流程。

Agent 内部：`retrieve(context) -> evidence[]`；`grade(question, answer, rubric) -> verdict`；`diagnose(attempts, verdict) -> error_labels[]`；`plan(mastery, diagnosis) -> action`；`explain(action, evidence, locale) -> feedback`。通过 Pydantic schema 严格校验结构输出，解析失败时回退安全模板而非无限重试。使用 ID/版本追踪每一步。

主数据库 schema：`users(id,role,locale)`, `courses`, `topics`, `concepts`, `materials`, `chunks`, `questions`, `rubrics`, `attempts`, `mastery_states`, `learning_sessions`, `agent_runs`, `experiment_runs`, `evaluation_items`。每次学生提交须有 `idempotency_key`，防止重复计分。用户 ID 必须从经过认证的上下文取得，不能信任浏览器传来的任意 ID。

## 4. 页面交互合同

1. `/` Landing：项目介绍、立即体验、多语言切换，说明 demo/real model 状态。
2. `/dashboard` 学生工作台：继续学习、主题卡、掌握率、待复习任务、最近记录。
3. `/learn/[topic]` 左侧章节树，中间问答和习题，右侧出处与进度；移动端改抽屉与上下布局。
4. `/practice/[session]` 逐题作答、提示计数、提交、rubric/错因反馈、下一步练习。
5. `/history` 答题记录、错误分类、重做入口。
6. `/teacher/materials` 上传材料、索引状态、来源清单；失败重试。
7. `/teacher/questions` 题库及出处、版本、冻结状态。
8. `/teacher/evaluation` 选择模式/数据集，发起可复现实验、查看指标和导出 CSV/JSON。

视觉：Notion 式浅色背景、极少颜色、左边栏、内容居中、清晰排版、淡色边框、圆角 8–12px；保留键盘导航、加载骨架、状态提醒。不能直接复制 Notion 商标、图形素材和页面代码。中文与英文文案放 `messages/zh.json` 与 `messages/en.json`，不允许在 React 组件中到处硬编码中英文字符串。

## 5. API 合同（最小）

| 方法 | 路由 | 输入/输出简要 | 必测 |
|---|---|---|---|
| GET | `/api/health` | 版本、数据库/模型状态 | 降级状态 |
| GET | `/api/topics` | 三主题及概念 | 无资料 |
| POST | `/api/sessions` | topic → session_id/first question | 身份隔离 |
| POST | `/api/attempts` | session_id,question_id,answer,idempotency_key → verdict/feedback/next action | 重复提交、无效答案 |
| GET | `/api/students/me/progress` | mastery/attempt history | 越权 |
| POST | `/api/teacher/materials` | 受限上传 → material_id/status | 文件类型、大小 |
| GET | `/api/teacher/questions` | 已审核题库分页 | 权限 |
| POST | `/api/teacher/evaluations` | mode,dataset_version,model_config → run_id | 配置缺失 |
| GET | `/api/teacher/evaluations/{id}` | metrics/sample_count/status | 非教师、错误状态 |
| GET | `/api/teacher/evaluations/{id}/export` | CSV/JSON | 无凭证、注入 |

API schema 与 TS 类型通过 OpenAPI 生成或单一 schema source 同步，避免两边手抄不一致。

## 6. OpenSpec change 划分与可执行文件计划

项目结构，所有真正创建动作在用户批准后由**用户电脑的本地 Codex**执行：

```
D:\LearnMate\
  repo\
    AGENTS.md
    openspec\config.yaml
    openspec\changes\
    docs\PROJECT_SPEC.md  docs\HANDOFF.md
    apps\web\src\app\...
    apps\web\messages\en.json  zh.json
    services\api\app\main.py
    services\api\app\routers\{auth,topics,attempts,teacher,evaluation}.py
    services\api\app\agents\{gateway,graph,nodes,schemas}.py
    services\api\app\domain\{grading,mastery,planner}.py
    services\api\app\data\{models,repository,ingest}.py
    services\api\tests\{test_auth,test_grading,test_mastery,test_evaluation}.py
    tests\e2e\{student-flow,teacher-flow,privacy}.spec.ts
    datasets\MANIFEST.md  datasets\seeds\
    compose.yaml .env.example README.md
  data\  cache\  backups\  exports\
```

### CH-01 foundation + identity（第 1 天上午）

**Specs**：local startup; separate roles; student isolation; i18n; shell layout.

**Tasks**：核对 D 空间与 Node/Python/Docker；初始化 Git/OpenSpec；建立 Next/FastAPI/Postgres 单体 repo 和锁文件；基础学生/教师体验入口；数据库迁移；英文中文语言资源；`/api/health`。**Acceptance**：双账号隔离、站点启动、一条 Playwright 登录/切换流程和 pytest 权限测试通过。**Commit**：`feat: foundation and identity`。

### CH-02 materials + verified question bank（第 1 天下午）

**Specs**：open course download with license manifest; evidence IDs; deterministic grading.

**Tasks**：HF Course 正式来源的许可检查和固定 revision；将三主题人工选定章节解析成带来源的 chunks；pgvector index；导入审核题库 seed 和 rubric；教师浏览题目；MCQ 纯代码评分；题库对答案核对。**Acceptance**：用固定查询找到原课件章节；每条引用有效；至少 30 道审核题可演示，最终目标 60–90；同题判分确定。**Commit**：`feat: grounded materials and curated bank`。

### CH-03 adaptive multi-agent + persistence（第 2 天全天）

**Specs**：prompt and schema contract; error labels; knowledge-state policy; repeatable workflow.

**Tasks**：实现 Gateway + 六角色有向流程；防无限调用上限；简答评分 rubric；明确错误类型 `{correct,concept_confusion,missing_key_point,unsupported_claim,ambiguous}`；精简规则掌握度算法；根据近期错误/提示计数选择 `hint,foundation,similar,advance,clarify`；保存尝试；学生学习页/历史/概览。**Acceptance**：同一学生两次回答使下一步任务改变；另一学生不受影响；重启后还在；模型离线时 UI 显示降级。**Commit**：`feat: adaptive learning loop`。

### CH-04 evaluations + polish（第 3 天上午）

**Specs**：configuration A/B/C and leakage-resistant evaluation; teacher metrics.

**Tasks**：固定评估集/题目级隔离；三配置共享 `model_id`、温度、输出上限；记录 prompt、dataset hash、结果 JSONL；评分 Accuracy/MAE/QWK 按数据类型合法选用，error Macro-F1 只在有真实误解 gold 时显示；A/B/C 对照；CSV/JSON 导出；教师面板；失败反馈。**Acceptance**：执行真实 runner 后才显示指标；没有 gold 的指标为 `N/A`；重复运行有可查 trace。**Commit**：`feat: reproducible evaluation`。

### CH-05 complete functional verification + public demo（第 3 天下午）

**Specs**：student E2E; teacher E2E; privacy; recovery; demo publish.

**Tasks**：完整 Playwright/pytest；手机视口核查；D 盘及缓存确认；敏感信息扫描；README 一键安装；免费可用的在线演示候选方案核验，若不能安全公开，则部署只读、无私人数据的前端样例并明确后端限制；最终 screenshot 和 walkthrough。**Acceptance**：演示流程实测、失败用例清单、真实部署地址（如成功）、提交 SHA、备份和完整交接。**Commit**：`test: verified demo release`。

**优先级冲突规则**：CH-01/02/03 不得为了赶发布而假通过；CH-04 数据集不足时真实标记 partial；CH-05 免费部署不可行时交付本地可运行 demo 和清晰说明。三天是时间盒，不是所有研究指标必然达标的保证。

## 7. 测试矩阵（必须执行而不是仅写文件）

| ID | 功能场景 | 通过标准 |
|---|---|---|
| F01 | 学生 A 首次进入并做题 | 题目/成绩/下一题可见 |
| F02 | 学生 A 错答两次 | 有错误标签，下一题按规则降基础 |
| F03 | 学生 A 正答且无提示 | mastery 更新且推进难度 |
| F04 | 学生 B 首次进入 | 看不到 A 的记录 |
| F05 | 浏览器刷新及 API 重启 | 会话和记录持久化 |
| F06 | 教师上传合法资料 | 可以查到有真实出处的段落 |
| F07 | 上传错误类型或超大文件 | 拒绝且安全报错 |
| F08 | 无证据/模型超时 | 清楚说明或安全降级，不捏造引用 |
| F09 | 同一请求重复 POST | 不会重复写入/重复加分 |
| F10 | A/B/C 真实实验 | 三份同条件输出，显示配置和数据版本 |
| F11 | 无误解 gold 数据 | Macro-F1 显示 N/A，不造数 |
| F12 | 手机视口，中文切英文 | 布局无关键遮挡，术语正常 |
| F13 | 教师 API 由学生调用 | 403/其他恰当拒绝 |
| F14 | 网络断开/数据库不可用 | 明确错误且已有数据可恢复 |

单元/服务测试：`pytest -q`; UI E2E：`npx playwright test`; 代码检查：`ruff check .`, `npm run lint`, `npm run build`; 实验：`python -m app.evaluation.run --config ... --dataset ...`（命令须由实际实现 README 核准）；测试失败必须修复或记录阻断。

## 8. Plus 三周额度：Token 与工作流预算管理

**原则**：没有公开固定等价公式可以把 Plus 三周额度换成确定的 token 值。实际受模型、任务类型、上下文长度、5 小时和每周窗口影响。每次查看 Codex 当前 Usage/remaining；不允许设置“无限额度”的自动循环。

额度分配采用**相对预算**，以 UI 报告的可用余额为基准，不是精确 token 配额：

| 阶段 | 分配占整个三周可用额度的建议上限 | 消耗控制 |
|---|---:|---|
| 方案确认/环境与资料验证 | 8% | 已做好方案，避免重新生成长文 |
| CH-01 基础工程 | 15% | 使用现成模板，不二次换栈 |
| CH-02 资料/题库 | 17% | 数据下载脚本化，题目小批量审核 |
| CH-03 多 Agent 核心 | 30% | 只维护一条图，固定输入输出 |
| CH-04 实验 | 15% | 本地脚本批评测，短提示 |
| CH-05 测试/交付 | 10% | 先复现失败，最小修复 |
| 意外修复储备 | 5% | 用完则停新功能 |

这些百分比只是**预算纪律**，无法读取精确剩余量时按阶段比例和实际用量校正。每次任务控制在单一 change、明确文件范围、约 20–45 分钟的可交付工作；不让 Codex 每次读全仓。修复时提供具体报错与相关模块，不粘贴大量重复日志。优先合理能力的快速模型做机械代码，复杂架构选择用更强推理模型，但不假定具体套餐可选模型固定。

**暂停门槛**：若剩余使用窗口无法完成当前测试+提交，立即保存 HANDOFF、提交可运行状态、停止下一 change。额度触顶时不要让进程无意义不断重试。由用户查看真实 reset 时间；不保证自动等待五小时后 Codex 能自行恢复工作。下次用 HANDOFF 恢复。

**开发 token 与软件推理成本分离**：Plus 不自动提供无限 OpenAI API 余额；若采用外部模型，需免费额度的实际确认或明确的独立 API 支出许可。评估先在 DEMO 下验证流程，再按可用模型运行少量真实案例。

## 9. D 盘、磁盘和 Git

- 文件夹：`D:\LearnMate\repo`（仓库），`data`（数据和数据库卷），`cache`（HF/pip/npm 模型与包缓存），`backups`，`exports`。
- 首次执行只做只读磁盘检测并确认 `D:` 存在、余量。运行 Docker Desktop 时 WSL2/镜像磁盘文件可能仍占 C 盘：需单独检查其数据位置，不能仅移动源码就声称所有数据在 D。
- `.env`, `.next`, `node_modules`, `.venv`, caches, DB volumes, raw private uploads, large downloaded datasets 全部 `.gitignore`；README 中保留 `data/manifest`、下载来源、固定 commit/revision 和 SHA256，不上传数据原始文件。
- `main` 保持可运行；每 change 一个分支或小提交，失败先测试定位，不 `git reset --hard`。每半天 commit/tag 和备份；数据库备份独立于 Git。
- 清理只处理确认无需保留的 build/cache 目录；在查看使用中的 volume 和项目路径后才提议删 Docker image 或缓存，不自动执行高风险删除。
- Windows 任务管理器/PowerShell 定期检查内存；关闭闲置模型进程，限制本地模型大小与并发；不强制系统级“释放 RAM”。

## 10. Codex 操作规则

1. 先在 D 盘放 `AGENTS.md` + 本文档 + 原始 Proposal；经用户确认后使用 OpenSpec 官方版本初始化；`openspec init` 输出的 Codex 指令优先于记忆中的命令名称。
2. 对每个 CH 调用对应的 `$openspec-propose`，审查 proposal/spec/design/tasks，确认不超过当前 change，再 apply / verify / archive；不要为每个按钮开一个 OpenSpec change，也不要把全部项目一次性塞进一个 prompt。
3. 先写核心功能测试，再实现通过；每次必须运行相应测试并记录实际结果。失败时修复根因，禁止删测试来制造绿色报告。
4. 严禁无关升级、无关文件重构、重新换技术栈、自动添加微服务与昂贵第三方服务。
5. 每轮必须更新 `docs/HANDOFF.md`：当前 branch/commit、完成范围、最新测试命令和结果、真实模型与数据状态、待办最小下一步、已知阻断、实际 Usage/reset 由用户提供。
6. 不要在公开 demo 暴露真实用户信息、API Key 或不可公开数据；所有公共链接都须实际检查后才能声称可用。

## 11. 选择经过与自检

考虑过 A `Streamlit + SQLite`（更快，但与已选择的 Notion 工作台及产品完整性冲突），B `Next.js + FastAPI + 受控多 Agent`（已选择），C `复杂云微服务 + 自主多 Agent`（三天和额度不允许）。保留 B。将“大型数据”与“小规模人工审核诊断集”明确分层，避免虚报数据集能力。

计划覆盖了：课程索引、题库、评分、诊断、记忆、练习、学生/教师页面、实验、i18n、移动端、公开演示条件、安全、功能测试、持久化、版本管理、恢复。仍需真实电脑确认：Windows 配置、D 盘空间、公开部署平台、可用零成本模型、实际数据许可与下载通道；这些是第一天验证，不是已被证明可行的事实。

## 12. 最终验收证据

`README.md` 一键本地启动命令；`.env.example`；真实数据来源与许可 manifest；固定题库版本；测试报告/截图；实验 run metadata + 样本数 + 逐条预测 + metrics；明确的 DEMO/LOCAL/API 标签；两名学生隔离演示；英文/中文和移动端；Git 提交与 HANDOFF；如发布成功附实际公开 URL。

**需要用户批准后才能开始 CH-01。**
