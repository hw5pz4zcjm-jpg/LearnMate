## Three operations
tokenize(text) typically returns token strings. convert_tokens_to_ids(tokens) maps them to integers. decode(ids) returns readable text. Calling the tokenizer directly combines operations and can handle pairs, padding and tensors.

## Worked example
~~~python
tokens = ["learn", "NLP"]
vocabulary = {"learn": 4, "NLP": 9}
ids = [vocabulary[token] for token in tokens]
reverse = {value: key for key, value in vocabulary.items()}
print(ids)  # [4, 9]
print(" ".join(reverse[i] for i in ids))  # learn NLP
~~~
Real decoding additionally handles subword merging, spaces and special tokens.

## Configuration compatibility
A model interprets IDs according to its training vocabulary. Another tokenizer can assign different meanings to the same IDs. Normalization and special-token configuration matter too.

Using a checkpoint's supplied tokenizer is a safe default, but different checkpoints can share compatible tokenizers. The older absolute same-checkpoint question has been adapted to the concrete incompatible BERT/GPT-2 pairing.

## Common mistakes
- Token strings are not integer IDs.
- Arbitrary class scores cannot be decoded as text token IDs.
- Equal vocabulary sizes do not establish matching ID mappings.

## Check yourself
Two vocabularies each contain ten thousand entries. What else would establish compatibility?
