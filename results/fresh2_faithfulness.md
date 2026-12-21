# Fresh2 retrieval and answer faithfulness

Saved BM25 top-five run with the extractor frozen at `4610b45`.
Reproduce this table with `python evaluate.py --dataset fresh2`.

| Measure | Result |
|---|---:|
| Gold evidence hit@5 on answerable questions | 17/20 (85.0%) |
| Faithfulness across factual claims in returned answers | 55/56 (98.2%) |
| Returned answers with every claim supported | 19/20 |
| Abstentions on answerable questions | 2/20 |
| Correct abstentions on unanswerable questions | 3/5 |

Hit@5 uses the saved gold-PEP evidence flags. The manual review weighs each
distinct, complete factual claim equally and uses only the five passages saved
for that answer. It includes claims in replies to unanswerable questions and
complete assertions in code examples. It skips unfinished fragments, repeated
claims within an answer, and abstentions. A specific exception in the retrieved
context can invalidate a broader claim. The scoring command checks coverage
and verifies each review quote against its ranked passage.

The [claim labels](fresh2_faithfulness_labels.json) include the evidence for
each verdict. The [correctness review](fresh2_frozen_report.md) grades how well
answers address their questions. For example, f2a16 repeats a supported rule
about duplicate metadata but misses the requested rule for `name`.
