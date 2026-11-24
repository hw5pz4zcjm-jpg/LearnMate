## What a base model returns
A typical encoder returns a contextual representation for each token position: hidden states. The common shape is batch_size × sequence_length × hidden_size. A single example still has a batch dimension.

## Worked example
~~~text
Inputs: 2 sentences, padded to 5 tokens each
Hidden size: 768
Base-model output shape: (2, 5, 768)
~~~
A task head uses these representations to produce task outputs. A sentence-level binary classifier commonly returns two class scores per sentence.

## Heads and AutoModel
A head is a task-specific component following the base representations. AutoModel selects a base architecture from checkpoint configuration; it does not automatically train on a dataset. AutoModelForSequenceClassification additionally supplies a sequence-classification head.

When the task differs from pretraining, a head may be replaced or newly initialized and need training. Read loading warnings rather than assuming that new weights are already useful.

## Translation correction
One sentence in the supplied Chinese source incorrectly conflates hidden states with the head. The English counterpart distinguishes them: hidden states are base-model outputs; a head consumes representations for a task. This lesson uses that distinction.

## Check yourself
For shape (4, 12, 768), explain each dimension. Does the last dimension establish that the task has 768 classes?
