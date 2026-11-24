## A relation requires both inputs
Paraphrase classification compares two meanings. Dropping one sentence removes the comparison target. A tokenizer's pair interface accepts both sentences and builds the model's expected input.

## Worked example: BERT
~~~text
[CLS] sentence A [SEP] sentence B [SEP]
type: 0   ...     0     1   ...     1
~~~
In this BERT example, token_type_ids describe input-segment membership. They are not the final equivalent/not-equivalent label. Other model families need not use the same field.

## Compare preprocessing methods
Tokenizing separately can produce each sentence's pieces, but arbitrarily joining outputs can omit required separators and fields. tokenizer(sentence_a, sentence_b) builds the configured pair representation.

## Common mistakes
- Paired input does not reduce the task to a length comparison.
- Special tokens and task labels have different roles.
- A complete explanation connects the relation-prediction goal with the paired model input.

## Check yourself
Choose two paraphrases of different lengths. Explain why their meaning, rather than their character count, determines the label.
