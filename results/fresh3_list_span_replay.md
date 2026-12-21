# Fresh3 list-span seen-question replay

This is a **seen-question regression replay**, not a new prospective score. It reuses the 25 ranked passage lists in [`fresh3_outputs.jsonl`](fresh3_outputs.jsonl) (SHA-256 `68589dfe1d620d75a0653e115cceda3b92b800ec53c582ca67229ff03fbb9ac8`) and compares the edited candidate with the [answer-type replay](fresh3_answer_type_replay.md). Both earlier replay reports and the first-run report are unchanged. No retrieval or API call was made. Candidate code SHA-256: `e3b9e45341c5c4c1506152ef1c5f5c419f46f4e94ac02487cf9994f9b0671b9b`.

The change splits flattened `; *` or `: *` list boundaries into exact-offset items. For a question requesting definitions of multiple named identifiers, the selector can assemble directly asserted items from one retrieved passage when the ordinary path lacks evidence. The 80-word span limit, subject checks, and answer-type rules remain fixed. The list path requires an exact leading identifier on each item, which excludes nearby items that merely mention a requested name.

All 25 raw replay answers and evidence links are in [`fresh3_list_span_replay.jsonl`](fresh3_list_span_replay.jsonl) (SHA-256 `b009bc1d0a9f2d20199ae6b0df75e4c149c01862ccb468cda39c9b631938c72e`). **Exactly one answer changed:**

| ID | Prior replay | List-span replay | Manual grade |
| --- | --- | --- | --- |
| f3a17 | `NOT IN DOCUMENTS` | `__origin__` points at the non-parameterized generic class; `__args__` is a tuple, possibly of length one, of generic types passed to `__class_getitem__`. | Complete |

Both evidence items come from saved rank 1, with exact offsets **662–739** and **740–865**. Their 10-word and 19-word spans retain the respective definition and qualifier. The nearby `__parameters__` item, which also mentions `__args__`, is excluded because its leading identifier is different.

Against the prior replay, Complete answerable answers rise from **7/20 to 8/20** and answerable abstentions fall from **13/20 to 12/20**. Correct unanswerable abstentions remain **5/5**, and observed off-topic replies remain **0**. The other 24 answers are byte-for-byte unchanged. Shared retrieval hit@5 remains 18/20 because the saved passages were reused.
