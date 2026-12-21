# Fresh3 answer-type seen-question regression replay

This is a **seen-question regression replay**, not a new prospective score. It reruns only the edited evidence-coverage candidate on the same 25 ranked passage lists in [`fresh3_outputs.jsonl`](fresh3_outputs.jsonl) (SHA-256 `68589dfe1d620d75a0653e115cceda3b92b800ec53c582ca67229ff03fbb9ac8`). It compares against the [prior subject-decomposition replay](fresh3_seen_question_replay.md). The first-run [`fresh3_report.md`](fresh3_report.md), both earlier output files, the baseline, and the 80-word span limit remain unchanged. No retrieval or API call was made. Candidate code SHA-256: `aadc381bf9076cf81b5ebe9f3e3bf4e362b10bf6184561f43e0a9a187d253582`.

## Pre-change rejection trace

The spans below are from the saved top five. “First rejection” follows the old candidate's check order; it is not inferred from the final abstention alone.

| ID | Gold evidence available to candidate? | First rejection before this change |
| --- | --- | --- |
| f3a01 | Yes, rank 1, 22 words; both blank-line counts | Classified as an actor *effect*. The effect check rejected the count evidence because `blank lines` had no actor-action match. |
| f3a02 | Yes, rank 1, 8 words; rule and “unless” exception | `according to the Zen of Python` was parsed as a required object; the gold span lacks those words. The later error-type classification would also have rejected a condition rather than an exception class. |
| f3a04 | Yes, rank 1, 49 words; both `__exit__` argument cases | The gold span passed `_support`, but the error-type conflict check then treated words following “arguments” as competing actor actions and returned `conflicting evidence`. |
| f3a10 | Yes, rank 1, 48 words; explicit permission and dynamic width/precision example | Classified as an actor *effect*; its effect check rejected the direct permission statement. |
| f3a17 | No. Rank 1 has both attributes inside one 126-word flattened sentence. | Span generation discarded the sentence at the unchanged 80-word limit. No answer-type check saw it. |
| f3a20 | Yes, rank 1, 79 words; TypedDict-only restriction | Classified as an actor *effect*; its effect check rejected the explicit restriction. |
| f3u03 | Accepted rank 3's tar-format statement | The question was classified as an actor effect. No check required a numeric compression-level value; the nearby PEP number was not evidence of one. |

The revised answer-type inference distinguishes a condition (“under what exception”) from a requested exception class, requires a stated numeric value linked to the asked quantity, checks both arms of a count or argument contrast, and accepts direct permission/restriction evidence without the actor-effect gate. Reference numbers such as a guide or PEP number do not count as values of another quantity. Synthetic positive and negative tests cover these distinctions.

## Replay changes

All 25 raw replay answers and evidence links are in [`fresh3_answer_type_replay.jsonl`](fresh3_answer_type_replay.jsonl) (SHA-256 `407c694adda6a7f227d34583937a46a48e4b2cc6bdd7e5806134012cd1ec4e8d`). Exactly six answers changed relative to the prior replay:

| ID | Prior replay | New replay | Manual grade |
| --- | --- | --- | --- |
| f3a01 | Abstained | Two blank lines for top-level definitions; one for methods | Complete |
| f3a02 | Abstained | Errors never pass silently unless explicitly silenced | Complete |
| f3a04 | Abstained | Three `None` arguments normally; exception type, value, and traceback on an exception | Complete |
| f3a10 | Abstained | Format specifiers may contain evaluated expressions, including dynamic width and precision | Complete |
| f3a20 | Abstained | `Required[]` and `NotRequired[]` outside a TypedDict item are an error | Complete |
| f3u03 | Off-topic tar-format reply | `NOT IN DOCUMENTS` | Correct unanswerable abstention |

On the 20 answerable questions, **Complete answers rose from 2/20 to 7/20**, and **abstentions fell from 18/20 to 13/20**. The only one of the six traced baseline-Complete questions still abstained on is `f3a17`, because its gold facts remain outside generated spans. On the five unanswerable questions, correct abstentions rose from **4/5 to 5/5**; the observed off-topic reply count fell from **1 to 0**. The other 19 answers are byte-for-byte unchanged. Shared retrieval hit@5 remains 18/20 because this replay reuses the saved passages.
