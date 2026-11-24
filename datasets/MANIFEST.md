# LearnMate 数据清单

## Hugging Face NLP Course

- 上游为 [huggingface/course](https://github.com/huggingface/course/tree/8b893f0ede6c781045692a7f892f25a0c92b4805)。固定提交、章节路径、主题、语言和原始文件 SHA‑256 见 `course.json`。
- 使用 Apache-2.0。导入脚本获取并校验 [该提交的许可证](https://github.com/huggingface/course/blob/8b893f0ede6c781045692a7f892f25a0c92b4805/LICENSE)。核查时上游该提交无 `NOTICE` 文件。
- 导入的是中英文原文片段，跳过代码、互动测验和展示组件。展示每条证据的章节、行范围和固定提交链接。原始下载文件存于项目忽略的 `.cache/hf-course`。
- 不使用课程示例作为学生错误诊断实验的人工真值。

## NLP 题库

question-bank.draft.json 含 30 道带固定出处的双语候选题。审核记录当前为空，候选题尚未导入正式题库。pytest 的小型夹具仅写入独立测试库。正式题库使用实际审核记录导入固定版本。

## BANKING77 公开意图分类

- 来源为 PolyAI 的 [task-specific-datasets](https://github.com/PolyAI-LDN/task-specific-datasets/tree/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data)，原始数据许可为 CC-BY-4.0。归属 PolyAI 和发表作者。数据清单见 `banking77.json`，保留源文件及许可证 SHA-256。
- 已保留 77 个类别，10,003 条训练行和 3,080 条测试行。B/C 检索只使用训练行，排除与任意测试行精确规范化相同的训练行。A/B/C 共用相同测试索引。
- 默认实验围绕六个意图以种子 42 选样。公开语料和测试标签与学生题库独立。数据不提供教学诊断或简答评分真值。

## 教学诊断流程用例

`teaching.synthetic.json` 包含六条项目编写的合成问答，明确声明 `annotation_source=synthetic`。这些样本与公开 BANKING77 和学习题库独立。合成参考用于工程流程检查，正式教学性能指标保持 N/A。课程出处使用既有固定版本证据 ID。
