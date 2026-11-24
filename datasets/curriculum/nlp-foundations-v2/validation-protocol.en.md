## Training loss does not establish held-out performance
Training loss measures fitting on training examples. Independent validation or testing is needed for unseen examples. Validation can guide development; reserve a separate test split for final evaluation.

## Worked example
~~~text
Observed: training loss falls from 0.8 to 0.2
Not yet measured: validation predictions and metrics
Supported conclusion: training loss decreased
Unsupported conclusion: validation accuracy necessarily improved
~~~

## Evaluation timing
The pinned English course uses eval_strategy to select epoch-based, step-based or disabled evaluation. Step-based evaluation also needs the relevant interval. The older Chinese source may use the previous name evaluation_strategy. Consult documentation matching the library version when running code.

## Variation between runs
A new task head can be randomly initialized. Initialization, data order and other settings may affect results. Record the model, split and configuration. Course example scores are not measured LearnMate results.

## Check yourself
What additional validation evidence would support a claim of improved generalization?
