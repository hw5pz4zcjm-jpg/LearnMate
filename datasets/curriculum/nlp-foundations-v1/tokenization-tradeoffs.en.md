## Three granularities
Word tokenization is intuitive but a fixed vocabulary can miss word forms. Character tokenization uses a smaller inventory while often producing longer input sequences.

Subword methods balance these trade-offs. Frequent words may stay whole while rare words split into reusable pieces. Exact splits depend on the algorithm and learned vocabulary.

## Worked example
~~~python
word_tokens = ["learning"]
character_tokens = list("learning")
teaching_subwords = ["learn", "ing"]
print(len(word_tokens), len(character_tokens), len(teaching_subwords))
# 1 8 2
~~~
The subword split is illustrative, not the claimed output of a particular tokenizer. Smaller inventories need not produce shorter sequences.

## Representing rare words
A word can be encoded when the tokenizer covers the necessary pieces. Some subword tokenizers still emit unknown tokens for unsupported input. Subword tokenization does not guarantee lossless representation of all text.

## Common mistakes
- Frequent words need not all split into characters.
- Pieces must be representable by the tokenizer.
- Consider coverage, sequence length and model constraints together.

## Check yourself
Count word and character tokens for one word. Why can vocabulary size alone not determine computational cost?
