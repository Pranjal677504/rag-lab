# Results

Dataset: `dev` (`questions.jsonl`, SHA-256 `51dfb9f34e8c`); corpus SHA-256 `38cb8bb088b8`; LLM: `none`.

Evidence in answer is a regex proxy, not a semantic correctness score.

## Retrieval (40 answerable questions)

| retriever | chunk words | title prefix | doc hit@5 | hit@1 | hit@3 | hit@5 | 95% CI hit@5 | MRR@10 |
|---|---|---|---|---|---|---|---|---|
| bm25 | 200 | yes | 0.97 | 0.50 | 0.78 | 0.85 | 0.72-0.95 | 0.65 |
| tfidf | 200 | yes | 0.93 | 0.40 | 0.68 | 0.75 | 0.60-0.88 | 0.57 |
| lsa | 200 | yes | 0.93 | 0.47 | 0.72 | 0.85 | 0.75-0.95 | 0.63 |
| hybrid | 200 | yes | 0.93 | 0.53 | 0.80 | 0.85 | 0.72-0.95 | 0.67 |
| bm25 | 200 | no | 0.97 | 0.47 | 0.70 | 0.82 | 0.70-0.93 | 0.62 |
| bm25 | 100 | yes | 0.95 | 0.55 | 0.75 | 0.80 | 0.68-0.93 | 0.67 |
| bm25 | 400 | yes | 0.97 | 0.55 | 0.82 | 0.88 | 0.75-0.97 | 0.70 |
| bm25+stem | 200 | yes | 0.97 | 0.53 | 0.80 | 0.93 | 0.85-1.00 | 0.68 |
| hybrid+stem | 200 | yes | 0.95 | 0.50 | 0.88 | 0.93 | 0.82-1.00 | 0.69 |

## Answers (bm25, top 5)

| generator | evidence in answer | faithfulness (LLM judge) | false abstain | abstain on unanswerable |
|---|---|---|---|---|
| extractive | 0.62 | n/a | 0.05 | 1.00 |

## Faithfulness judge accuracy

| judge | verbatim | paraphrase | negation | number_swap | entity_swap | addition | total |
|---|---|---|---|---|---|---|---|
| lexical | 3/3 | 0/4 | 4/4 | 1/2 | 0/3 | 2/2 | 10/18 |
