## 先定义预测目标
文本分类为样本分配类别。MRPC 的一个样本是一对句子，目标是判断二者是否语义等价，句长相同不等于意思相同。

GLUE 是包含多个语言理解任务的评测基准，MRPC 是其中一个数据集任务，二者不是同一层级。

## 例题：标签需要映射
~~~python
label_names = {0: "not_equivalent", 1: "equivalent"}
predicted_id = 0
print(label_names[predicted_id])  # not_equivalent
~~~
这里遵循课程 MRPC 的映射。另一任务可能把 0 用作完全不同的类别，不能跨数据集猜测标签含义。

## 训练、验证与测试
训练集用于拟合参数，验证集用于开发期间的选择和检查，测试集用于最终评估。课程加载出的 MRPC 包含这三种划分。某些公开测试集不提供可直接使用的真实标签，不能因此编造评估结果。

## 学会读数据卡
查看任务类型、字段含义、类别名称、许可和划分，而不只看数据集名称。例如原测验中的 ArSarcasm 含 sentiment、sarcasm 和 dialect 等字段。其 sentiment 标签包括 negative、neutral、positive，因此可以支持情感分类，但这不是该数据集唯一可能的任务。
[固定版本元数据](https://huggingface.co/datasets/iabufarha/ar_sarcasm/blob/a100ad9cb6627c33f145f6b60c1104d519f64555/dataset_infos.json)

## 常见误区与自检
- 不能从标签 ID 的数值推断类别。
- 验证与测试数据不应作为训练标签来源。
- 给出一个任务的输入单位、输出类别和标签映射，再检查三者是否一致。
