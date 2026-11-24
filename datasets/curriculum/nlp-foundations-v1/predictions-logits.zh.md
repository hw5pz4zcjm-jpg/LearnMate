## 预测结果中有什么
课程的Trainer预测结果包含predictions、label_ids和metrics。分类器的原始predictions通常是每类的分数，不能直接把分数值当作类别编号。

## 例题：从零开始编号
~~~python
logits = [-2.0, 0.1, 0.7]
predicted_id = max(range(len(logits)), key=logits.__getitem__)
print(predicted_id)  # 2
~~~
最大分数是0.7，位于索引2，所以预测类别ID为2。logit不一定是概率，0.7也不表示70%的正确概率。

## 多个样本
~~~python
rows = [[2.0, 0.1], [-1.0, 3.0]]
predictions = [max(range(len(row)), key=row.__getitem__) for row in rows]
print(predictions)  # [0, 1]
~~~
每个样本独立选类别维度上的最大值。不要在整个批次中只找一个全局最大位置。实际遇到分数相同的情况，应说明所用实现的处理规则。

## 自检
把分数[5, 2]和标签ID[0, 1]混在一起会有什么问题？请区分模型输出与评价参照。
