## What prediction outputs contain
The course's Trainer prediction result includes predictions, label_ids and metrics. Raw classification predictions commonly contain a score for each class. A score value is not itself a class ID.

## Worked example: zero-based indexing
~~~python
logits = [-2.0, 0.1, 0.7]
predicted_id = max(range(len(logits)), key=logits.__getitem__)
print(predicted_id)  # 2
~~~
The largest score is 0.7 at index 2. Therefore the class ID is 2. A logit need not be a probability; 0.7 does not automatically mean a 70 percent confidence.

## Multiple examples
~~~python
rows = [[2.0, 0.1], [-1.0, 3.0]]
predictions = [max(range(len(row)), key=row.__getitem__) for row in rows]
print(predictions)  # [0, 1]
~~~
Choose along the class dimension for each example. Do not select one global maximum across the entire batch. State the implementation's tie-breaking behavior when ties matter.

## Check yourself
Explain the difference between model scores and the reference labels used for evaluation.
