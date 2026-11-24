## Why batches need structure
Models commonly process rectangular tensors. Variable-length text needs a padding/truncation policy. A collate function assembles examples into a batch. DataCollatorWithPadding is a particular collator that also pads inputs.

## Worked example
~~~python
lengths = [3, 5, 2]
batch_max = max(lengths)
padding = [batch_max - n for n in lengths]
print(padding, sum(padding))  # [2, 0, 3] 5
~~~
If the dataset maximum is 20 but this batch needs only 5 positions, padding every example to 20 wastes more positions. Dynamic padding follows the current batch maximum.

## Tool responsibilities
Preprocessing converts records to model fields. Collating assembles examples. Trainer provides a higher-level training interface. Accelerate adapts existing loops to hardware and distributed configurations. It is not a new model collection and does not guarantee higher accuracy.

## Common mistakes
Not every collator must pad. Fewer padding positions do not change label semantics. A claim about savings must state which padding strategies are compared.

## Check yourself
For lengths [2, 4], calculate padding under the batch maximum and under a fixed length of 10.
