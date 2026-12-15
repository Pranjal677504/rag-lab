# q01–q40 answer audit

The same 40 development questions in `eval/questions.jsonl` were rerun with the default BM25 retriever, top five chunks, and extractive selector (`python evaluate.py`). These are semantic answer labels, distinct from the evidence-regex proxy in `results.md`.

| Audit | Complete | Partial | Wrong | Abstained |
|---|---:|---:|---:|---:|
| Original supplied baseline | 15 | 5 | 14 | 6 |
| After import-order fix | 16 | 4 | 14 | 6 |

The only changed answer is q02. Its top-ranked PEP 8 `Imports` chunk contains the entire ordered list: standard library, related third party, then local application/library specific imports. The previous two-sentence candidate window returned `Imports should be grouped in the following order: 1. Standard library imports. 2.` The selector now returns the whole numbered sequence, and a regression test asserts all three items and their order.

## Remaining failures

`Evidence hit` means one of the top five chunks from the gold PEP matches the question's evidence regex. It does not mean the selected answer uses that chunk.

| ID | Label | Evidence hit | Observed failure |
|---|---|---|---|
| q01 | Abstained | Yes | Misses the 79-character line limit. |
| q03 | Wrong | Yes | Selects the introduction to the aphorisms instead of “Explicit is better than implicit.” |
| q05 | Abstained | Yes | Misses the `@` decorator marker and Java influence. |
| q07 | Partial | Yes | Describes delegation but omits `yield from <expr>`. |
| q08 | Wrong | Yes | Gives virtual-environment placeholder names instead of `pyvenv.cfg`. |
| q09 | Partial | Yes | Discusses compatible-release rules and shows `~=1` only in a prohibition; the `~=` operator is not stated directly. |
| q11 | Wrong | Yes | Discusses `await` grammar instead of the prohibition on `yield` in `async def`. |
| q13 | Wrong | Yes | Discusses `build_wheel` metadata behavior but does not identify the required wheel-building hook. |
| q14 | Wrong | No | Returns build-environment requirements instead of `pyproject.toml`. |
| q15 | Partial | Yes | Names `[build-system]` but describes when it may be absent, not its role in listing build requirements. |
| q18 | Wrong | Yes | Gives an unrelated initial-value sentence instead of the mutable-default restriction. |
| q19 | Abstained | Yes | Misses `__post_init__`. |
| q20 | Abstained | No | Misses the “walrus” nickname. |
| q21 | Wrong | No | Returns an unrelated discussion of `typing` and `builtins` instead of `list[str]`. |
| q23 | Partial | No | Explains required versus optional TypedDict keys but omits `total=False`. |
| q25 | Wrong | No | Selects an unrelated metadata passage instead of `Annotated[...]`. |
| q27 | Wrong | Yes | Selects an unrelated `@coroutine` example instead of `ParamSpec`. |
| q28 | Abstained | No | Misses the “any valid expression” decorator change. |
| q29 | Wrong | Yes | Mentions a new core-metadata table but omits `[project]`. |
| q30 | Wrong | Yes | Describes name bindings instead of `_` as a wildcard pattern. |
| q31 | Wrong | Yes | Returns an unrelated exception traceback passage instead of “guard.” |
| q33 | Wrong | Yes | Returns an objections sentence instead of `except*`. |
| q39 | Abstained | Yes | Misses the `rcN` release-candidate form. |
| q40 | Wrong | Yes | Returns pattern-binding prose instead of the rule prohibiting an unparenthesized standalone assignment expression. |

Among the 18 remaining partial or wrong answers, 14 had relevant evidence in the top five. The main unresolved issue is selection: a question-word overlap score often prefers topical or unrelated prose over the answer-bearing span. The four partial or wrong answers without an evidence hit (q14, q21, q23, q25), plus two abstentions without a hit (q20, q28), need retrieval or question wording work. The other abstentions (q01, q05, q19, q39) have evidence available but the selector rejects it.

The regex proxy reports 16/40 evidence matches and 34/40 retrieval hits. Its matches do not establish completeness or correctness; for example, q09 mentions `~=` only in a prohibition and q15 names the right table without explaining its role.
