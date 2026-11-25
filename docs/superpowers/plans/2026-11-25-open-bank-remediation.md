# 千题扩展与错因推荐 Implementation Plan

**Goal:** 超过1000道可追溯知识题，按错项解释推荐未做的不同同类题。
**Architecture:** 混合许可扩展库独立冻结，来源原文件哈希可核对；细分skill限制推荐，沿用有界会话与确定性选择题评分。
**Tech Stack:** 当前Next/FastAPI/PostgreSQL；YAML仅用于可重复导入，安全Markdown及数学显示。
**Spec:** openspec/changes/archive/2026-11-25-ch-03-open-bank-remediation/design.md

## Global Constraints
本地非商业用途；无付费API，无伪造人审或教学效果；旧课程与旧会话保留；英文原题明确标注。

## Review Focus
原题和同文题排除；学生已答记录隔离；原题订正与推荐会话幂等分开；上游无why时不假称具体误区；许可和答案不能随转换丢失。

## Task 1: 数据
- [x] tests/test_open_bank.py先验证>1000去重题、SHA、许可与合法答案；看到失败再实现app/open_bank.py和scripts/build_open_bank.py。
- [x] 保留固定上游原文件和LICENSES，记录排除原因及数量。长题面与解释完整保留，旧序列化不变。

## Task 2: 数据库与有限练习
- [x] 0014迁移及导入冻结；目录和10题上限入口；test_open_practice.py先失败再实现，验证学生隔离/答案保密/评估双向隔离。
- [x] 更新启动说明及来源清单。

## Task 3: 推荐
- [x] test_remediation.py先失败再实现app/remediation.py；输入题/错项/已答集合，输出同skill不同题及依据；不能只按大主题。
- [x] 单题开启接口和报告推荐，重复开启恢复、跨学生404及模块完整检测不变。

## Task 4: 页面与交付
- [x] 扩展题库页、英文题标记、引用/许可、错误推荐及数学显示，浏览器验证真实闭环。
- [x] 一次完整后端回归、lint/build和关键e2e；修复只读审查问题，更新HANDOFF，提交归档。
