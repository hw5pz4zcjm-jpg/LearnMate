## From text to model input
A tokenizer splits text into tokens and maps them to integer IDs. Tokens may be words, subwords or characters. An input ID is neither a sentence position nor a final class label.

## Worked example: a small vocabulary
~~~python
vocabulary = {"[UNK]": 0, "learn": 1, "NLP": 2}
words = "learn NLP today".split()
ids = [vocabulary.get(word, 0) for word in words]
print(ids)  # [1, 2, 0]
~~~
This simplified example demonstrates word tokenization and unknown tokens. Real tokenizers can also normalize text, handle punctuation and use subwords or special tokens. The meaning of an ID depends on the vocabulary.

## Understand the pipeline
Text generation commonly uses encoding, model prediction and decoding. Classification usually produces class scores requiring different postprocessing. Those scores are not text token IDs.

## Common mistakes
- Unknown tokens describe an input representation issue, not an unknown output category.
- Vocabulary IDs and task labels play different roles.
- Larger IDs do not mean greater importance.

## Check yourself
If learn maps to 8 instead of 1, does ID 1 still refer to it? Consult the vocabulary.
