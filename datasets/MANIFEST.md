# LearnMate 数据清单

## Hugging Face NLP Course

- 上游为 [huggingface/course](https://github.com/huggingface/course/tree/8b893f0ede6c781045692a7f892f25a0c92b4805)。固定提交、章节路径、主题、语言和原始文件 SHA‑256 见 `course.json`。
- 使用 Apache-2.0。导入脚本获取并校验 [该提交的许可证](https://github.com/huggingface/course/blob/8b893f0ede6c781045692a7f892f25a0c92b4805/LICENSE)。核查时上游该提交无 `NOTICE` 文件。
- 导入的是中英文原文片段，跳过代码、互动测验和展示组件。展示每条证据的章节、行范围和固定提交链接。原始下载文件存于项目忽略的 `.cache/hf-course`。
- 不使用课程示例作为学生错误诊断实验的人工真值。

## NLP 题库

question-bank.draft.json 含 30 道带固定出处的双语候选题。审核记录当前为空，候选题尚未导入正式题库。pytest 的小型夹具仅写入独立测试库。正式题库使用实际审核记录导入固定版本。
