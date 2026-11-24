## 三种操作
tokenize(text) 通常返回词元字符串列表；convert_tokens_to_ids(tokens) 将其映射为整数；decode(ids) 把 ID 转成可读文本。直接调用 tokenizer 是常用组合入口，还可处理句对、填充和张量输出。

## 可手算的例子
~~~python
tokens = ["learn", "NLP"]
vocabulary = {"learn": 4, "NLP": 9}
ids = [vocabulary[token] for token in tokens]
reverse = {value: key for key, value in vocabulary.items()}
print(ids)  # [4, 9]
print(" ".join(reverse[i] for i in ids))  # learn NLP
~~~
真实解码还处理子词合并、空格与特殊词元，不等于简单连接字符串。

## 配置为什么必须兼容
模型根据训练时的词表理解 ID。另一分词器可能赋予同一数字不同含义，还可能使用不同归一化或特殊词元。使用模型配套分词器是稳妥默认做法，但不同检查点也可能共享兼容配置。

本模块已修订公开题中“必须来自同一检查点”的绝对表述，改为核对 BERT 分词器与 GPT-2 的具体不匹配情况。

## 常见误区
- tokenize 的输出通常不是整数。
- 分类分数不能直接当作文本词元 ID 解码。
- 词表大小相同并不证明 ID 对应关系相同。

## 自检
两张词表都含一万个条目，还需要核对什么才能确认兼容？
