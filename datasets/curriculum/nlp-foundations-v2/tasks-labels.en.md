## Define the prediction target
Text classification assigns categories to examples. In MRPC an example is a sentence pair and the target describes semantic equivalence. Equal sentence length does not establish equal meaning.

GLUE groups multiple language-understanding tasks; MRPC is one dataset/task within that benchmark.

## Worked example: label mappings
~~~python
label_names = {0: "not_equivalent", 1: "equivalent"}
predicted_id = 0
print(label_names[predicted_id])  # not_equivalent
~~~
This uses the course's MRPC mapping. Another task may assign ID 0 to a completely different category.

## Training, validation and test splits
Training examples fit parameters. Validation supports development decisions. A held-out test split supports final evaluation. The loaded MRPC dataset contains all three. Public test sets may withhold usable ground-truth labels; unavailable labels cannot justify invented metrics.

## Read the dataset card
Inspect task categories, fields, class names, licensing and splits. The course quiz's ArSarcasm example has sentiment, sarcasm and dialect fields. Its sentiment classes include negative, neutral and positive, so sentiment classification is supported alongside other possible tasks.
[Pinned metadata](https://huggingface.co/datasets/iabufarha/ar_sarcasm/blob/a100ad9cb6627c33f145f6b60c1104d519f64555/dataset_infos.json)

## Common mistakes and self-check
Never infer class semantics from numeric IDs or silently reuse evaluation labels for training. State one task's input unit, output categories and label mapping, then check their consistency.
