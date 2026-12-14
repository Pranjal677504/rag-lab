# What failed and why

This documents the original baseline. The current offline code uses syntax-aware tokens, BM25 as its default retriever, and a short-passage extractive selector with abstention checks. See `results/results.md` and `results/results_heldout.md` for current scores.

**Setup.** 30 PEPs, 1,149 chunks, 40 answerable and 5 unanswerable questions. No neural embeddings or LLM were used for the numbers below.

## 1. Retrieval: word-form mismatch (hybrid hit@5 = 33/40)
"What **restriction** on **decorator** syntax was lifted?" ranked the PEP 614 answer chunk 277th. The abstract says "limitations" and "decorators", the title says "Restrictions", and the tokenizer does no stemming. Stripping plurals moved it to rank 3, and raised BM25 hit@5 from 0.85 to 0.93.

*Caveat:* I added this fix after reading failures on these same questions, the gain is only 3 questions net, and the confidence intervals overlap. It needs a held-out set.

## 2. Retrieval: symbols and vocabulary
The tokenizer drops punctuation, so `:=`, `~=`, `|` and `except*` are invisible or reduced to a common word. "Nickname of the := operator" has only "nickname" and "operator" to work with, and the answer says "walrus". One question ("Since this change, ...") is badly posed: it names no change. I kept it and count it as a miss.

## 3. Generation: right chunk, wrong sentence (22 of 33 retrieval hits)
The extractive baseline picks the sentence sharing the most rare words with the question, so it finds sentences *about* the topic rather than *answering* it. Asked how to make TypedDict keys optional, it replied that all keys must be present by default. Only 11 of 40 answers contained the evidence.

## 4. Abstention: confident on unanswerable questions (2/5 abstained)
A two-shared-words threshold cannot tell topical overlap from an answer.

## 5. Faithfulness judge: lexical overlap is worse than rejecting everything
The word-overlap judge scored **7/18**. Rejecting every claim would score 11/18.

| failure | score | why |
|---|---|---|
| paraphrase | 0/4 | correct claims use different words |
| negation | 1/4 | adding "not" barely changes overlap |
| entity swap | 0/3 | one wrong word out of many still clears 70% |

Extractive answers are copied from the context, so an overlap judge would rate them faithful even when they answer the wrong question. **Faithfulness alone says nothing about correctness.**

## Limits
One author wrote the questions and judge cases with the documents in view. The evidence regexes are sometimes loose ("java") or strict. n = 40 is small.

The latest local revision retains short answers such as "Readability counts," gives more weight to distinctive question terms, and abstains when retrieval supplies only generic overlap. Its evidence proxy is 16/40 on development and 7/8 on the earlier held-out set; unanswerable abstention is 5/5 and 2/2. The held-out failures were examined while making this revision, so these numbers are regression results. One answerable question now abstains because its evidence is outside the default top-five chunks.

## Next
1. Create a new untouched test set and manually grade its answers; the regex metric is only a proxy.
2. Run `--llm` and compare its answer quality and faithfulness judge with the offline baseline and 18 judge traps.
3. Expand the held-out set, especially unanswerable questions, before tuning abstention thresholds or adding a reranker.
