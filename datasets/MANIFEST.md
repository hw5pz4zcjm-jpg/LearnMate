# LearnMate 数据清单

## Hugging Face NLP Course

- 上游为 [huggingface/course](https://github.com/huggingface/course/tree/8b893f0ede6c781045692a7f892f25a0c92b4805)。固定提交、章节路径、主题、语言和原始文件 SHA‑256 见 `course.json`。
- 使用 Apache-2.0。导入脚本获取并校验 [该提交的许可证](https://github.com/huggingface/course/blob/8b893f0ede6c781045692a7f892f25a0c92b4805/LICENSE)。核查时上游该提交无 `NOTICE` 文件。
- 检索索引导入61份中英文资料的2797个原文片段，跳过代码、互动测验和展示组件。模块学习另用完整行段保留代码。每条证据展示章节、行范围和固定提交链接。原始下载文件存于项目忽略的 `.cache/hf-course`。2026-11-26增补45份正文；官方中英文第一章目录并不一致，分别选择有效正文，不把测验页作为课程。scripts/expand_course_sources.py核对固定提交Git blob，再记录SHA-256；导入再次验证SHA-256。
- 不使用课程示例作为学生错误诊断实验的人工真值。

## NLP 题库

question-bank.draft.json 含 30 道带固定出处的双语候选题。审核记录当前为空，候选题尚未导入正式题库。pytest 的小型夹具仅写入独立测试库。正式题库使用实际审核记录导入固定版本。

## BANKING77 公开意图分类

- 来源为 PolyAI 的 [task-specific-datasets](https://github.com/PolyAI-LDN/task-specific-datasets/tree/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data)，原始数据许可为 CC-BY-4.0。归属 PolyAI 和发表作者。数据清单见 `banking77.json`，保留源文件及许可证 SHA-256。
- 已保留 77 个类别，10,003 条训练行和 3,080 条测试行。B/C 检索只使用训练行，排除与任意测试行精确规范化相同的训练行。A/B/C 共用相同测试索引。
- 默认实验围绕六个意图以种子 42 选样。公开语料和测试标签与学生题库独立。数据不提供教学诊断或简答评分真值。

## 教学诊断流程用例

`teaching.synthetic.json` 包含六条项目编写的合成问答，明确声明 `annotation_source=synthetic`。这些样本与公开 BANKING77 和学习题库独立。合成参考用于工程流程检查，正式教学性能指标保持 N/A。课程出处使用既有固定版本证据 ID。


## 可用公开课程练习

public-course-bank.json 的版本为 public-hf-course-v4，包含43道双语练习（37道选择题、6道简答题）。12道官方单选题来自 huggingface/course，31道为本项目根据已引用课程段落编写的改编题。本地人工审核状态为 pending，原人工审核库保持独立，未创建审核署名。

官方测验使用固定修订 8b893f0ede6c781045692a7f892f25a0c92b4805 的英文第二章9.mdx、中文第二章8.mdx、中文第三章6.mdx，以及历史修订 be9d37616499cdf4305b8b883746887445c8416d 的英文第三章6.mdx。中英文选项和答案键逐项核对；排除多选题及中英文选项不对应的题目。题干包含的代码上下文保留，HTML标记转换为纯文本，保留原始逐选项解释。

上游文件和 Apache-2.0 许可证保存在 upstream/hf-course-quiz，逐文件SHA-256及行号链接保存在目录JSON的 sources 和 source_urls 字段。归属 Hugging Face 及课程贡献者。课程改编题与新增提示/解析属于本项目的派生内容，明确标注 course_adapted；不将其宣称为上游原题或已获独立人工审核。

运行导入时检查原始文件哈希、许可、两个语言版本的选项与答案键、改编题课程依据，以及与教学评估题面的隔离。同一版本内容变更将被拒绝。旧版本和学习记录保留。

上游原始文件使用 .gitattributes 的 -text 保留字节，避免 Windows 换行转换使 SHA-256 失效。上游原有尾随空白不做清理。

## 模块课程与内容校正

当前 curriculum/nlp-foundations-v2/catalog.json 绑定10个模块、20份中英文讲义、26段固定原文范围及完整43题快照；nlp-foundations-v1 作为历史版本保留。每份讲义、题库快照、原始文件和原文节选均核对 SHA-256，目录注册到数据库后冻结。课程讲义是本项目编写的派生学习内容，独立人工复核待完成。

v3题库将 hf-c2-q10 改为明确词表和配置条件的课程改编题，修正 hf-c2-q1 中文的任务范围。v4进一步补充 hf-c2-q2 中文“基础模型、隐藏状态”范围，与英文一致，因此当前为12道上游原题、31道改编题。原题的逐选项解释也与固定源文件核对。旧版不覆盖。

representations-heads 中文讲义指出上游把隐藏状态误称模型头的歧义，并用英文原文和张量形状解释二者。validation-protocol 标明中英文训练参数名称的版本差异。MDX阅读只保留PyTorch分支，清除展示组件、重复代码围栏和已确认的行号残留；不执行MDX、脚本或例题代码，不修改原始缓存文件。讲义与题目不得用于宣称真实学生效果或替代人工教学评估真值。

## 千题扩展知识库（当前 open-ml-recall-v3）
来源为 https://github.com/mtoan651/ml-recall/tree/75dab4b8e0f0d65fff03404744ec45f0df7bc756 ，当前筛选1298道英文单选/判断知识题，38个细分知识点；加原课程43题，共1341道去重可用题。未把数据集标注样本、中英文副本、历史版本、测试题或待审核候选计入。

范围为NLP/LLM及其训练、分类、评估、ML/DL/统计基础。公开社区对Hugging Face、Microsoft、Google MLCC、MMLU-Redux、D2L等来源进行了整理/改编，并非全部为原机构官方题。当前1298题均只有上游AI检查记录，本地独立教师复核待完成。

open-bank/manifest.json保留原文件SHA、转换后SHA和排除计数。source-records.json仅保存所选题目的原始记录，保留固定文件行链接、原答案、解释和参考来源；不转存私人题的相邻原文。剔除246项许可/用途不符、970项非单选、36项缺图、4项重复、6项无审核/引用记录。v1/v2快照保留于history，v3优先旧文件去重并逐字段保留原1101题，当前新练习只用v3。

混合许可为MIT239、Apache-2.0共168、CC-BY-4.0共485、CC-BY-SA-4.0共273、CC-BY-SA-3.0共16、CC-BY-NC-SA-4.0共117。完整上游归属说明、内容许可及来源登记保存在open-bank；Apache文本及CC规范许可链接保留。转换为LearnMate格式、规范化首尾空白、筛选去重属于本地改动。当前用途为本地非商业课程学习，各题沿用对应来源许可。

详细方法与局限见 docs/OPEN_BANK.md。转换一致性、答案键和哈希检查不等于对所有上游知识答案的人工鉴定。
