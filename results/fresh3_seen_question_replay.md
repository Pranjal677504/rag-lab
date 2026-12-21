# Fresh3 seen-question regression replay

This is a **seen-question regression replay**, not a new prospective evaluation. It reuses each of the 25 ranked passage lists in [`fresh3_outputs.jsonl`](fresh3_outputs.jsonl) (SHA-256 `68589dfe1d620d75a0653e115cceda3b92b800ec53c582ca67229ff03fbb9ac8`) and reruns only the edited evidence-coverage candidate. There was no retrieval, baseline rerun, or API call. The original [`fresh3_report.md`](fresh3_report.md) and first-run outputs remain unchanged. Candidate code SHA-256 for this replay: `9c935a247d5ecaba8f355c90937787ae310942fb514a42e5fe3bab206a5b4c7c`.

All 25 replay answers and candidate evidence spans are saved in [`fresh3_seen_question_replay.jsonl`](fresh3_seen_question_replay.jsonl) (SHA-256 `89fe33e2cc2f17c14672ebeffa64a53f30d95aa0e888544a5181a125bf3a3442`). **Only two answers changed:**

| ID | Original candidate | Replay candidate | Manual grade | Evidence |
| --- | --- | --- | --- | --- |
| f3a03 | `NOT IN DOCUMENTS` | The package docstring should list the modules and subpackages it exports; the selected span also includes adjacent module-docstring advice. | Complete | Saved rank 1 |
| f3a06 | `NOT IN DOCUMENTS` | Shell activation scripts add the venv `bin` or `Scripts` directory to the front of the user's PATH. | Complete | Saved rank 1 |

For the 20 answerable questions, the replay candidate has **2 Complete and 18 Abstained** answers. Six of the eight questions the baseline answered completely still receive `NOT IN DOCUMENTS`: `f3a01`, `f3a02`, `f3a04`, `f3a10`, `f3a17`, and `f3a20`. The unchanged 80-word span limit still drops the combined `__origin__`/`__args__` evidence for `f3a17`; other cases remain limited by their existing answer-type, condition, or multi-part checks. Shared retrieval hit@5 remains 18/20 because the saved passages were reused.

On the five unanswerable questions, the candidate's answers did not change: **4/5 correct abstentions**. `f3u03` still gives an off-topic reply about gzipped tar format rather than the requested numeric gzip compression level. That statement is supported by saved rank 3, but it does not answer the question. No unanswerable question gained a new unsupported or off-topic reply in this replay.
