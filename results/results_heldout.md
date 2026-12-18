# Results

Dataset: `heldout` (`heldout.jsonl`, SHA-256 `02347008bfd5`); corpus SHA-256 `38cb8bb088b8`; LLM: `none`.

Evidence in answer is a regex proxy, not a semantic correctness score.

## Retrieval (8 answerable questions)

| retriever | chunk words | title prefix | doc hit@5 | hit@1 | hit@3 | hit@5 | 95% CI hit@5 | MRR@10 |
|---|---|---|---|---|---|---|---|---|
| bm25 | 200 | yes | 1.00 | 0.75 | 0.88 | 0.88 | 0.62-1.00 | 0.81 |
| tfidf | 200 | yes | 1.00 | 0.38 | 0.88 | 0.88 | 0.62-1.00 | 0.60 |
| lsa | 200 | yes | 1.00 | 0.38 | 0.75 | 0.88 | 0.62-1.00 | 0.57 |
| hybrid | 200 | yes | 1.00 | 0.50 | 0.88 | 0.88 | 0.62-1.00 | 0.69 |
| bm25 | 200 | no | 1.00 | 0.62 | 0.75 | 0.75 | 0.38-1.00 | 0.69 |
| bm25 | 100 | yes | 0.88 | 0.75 | 0.88 | 0.88 | 0.62-1.00 | 0.81 |
| bm25 | 400 | yes | 1.00 | 0.75 | 0.88 | 0.88 | 0.62-1.00 | 0.83 |
| bm25+stem | 200 | yes | 1.00 | 0.62 | 0.88 | 0.88 | 0.62-1.00 | 0.76 |
| hybrid+stem | 200 | yes | 1.00 | 0.75 | 0.88 | 0.88 | 0.62-1.00 | 0.79 |

## Answers (bm25, top 5)

| generator | evidence in answer | faithfulness (LLM judge) | false abstain | abstain on unanswerable |
|---|---|---|---|---|
| extractive | 0.75 | n/a | 0.12 | 1.00 |

## Faithfulness judge accuracy

| judge | verbatim | paraphrase | negation | number_swap | entity_swap | addition | total |
|---|---|---|---|---|---|---|---|
| lexical | 3/3 | 0/4 | 4/4 | 1/2 | 0/3 | 2/2 | 10/18 |
