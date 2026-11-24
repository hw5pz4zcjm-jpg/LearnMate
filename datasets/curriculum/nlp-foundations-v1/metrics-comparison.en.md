## Evaluation needs a reference
Derive a class prediction for each example and compare it with that same example's ground-truth label. Vocabulary entries are not reference labels. compute_metrics consumes predictions and references, then returns named metric values.

## Worked example: accuracy
~~~python
predicted = [1, 0, 1, 0]
reference = [1, 1, 0, 0]
correct = sum(p == y for p, y in zip(predicted, reference))
print(correct / len(reference))  # 0.5
~~~
Only the first and fourth examples match, so accuracy is 2/4. Check equal lengths and aligned ordering before comparison; do not silently drop unpaired examples.

## Binary F1
With class 1 positive, this example has TP=1, FP=1, FN=1 and TN=1.
- Precision = TP / (TP + FP) = 1/2
- Recall = TP / (TP + FN) = 1/2
- F1 = 2TP / (2TP + FP + FN) = 1/2

State how undefined zero-denominator cases are handled. Macro, micro and weighted averages differ for multiclass tasks.

## Interpret multiple metrics
If 90 of 100 examples are negative, predicting every example as negative gives 90 percent accuracy but zero positive-class recall. The MRPC course example reports both accuracy and F1. Its particular scores are source examples, not LearnMate experiments.

## Output structure
~~~python
metrics = {"accuracy": 0.5, "f1": 0.5}
~~~
Preserve denominators, label definitions, predictions and calculation conventions so results can be checked.
