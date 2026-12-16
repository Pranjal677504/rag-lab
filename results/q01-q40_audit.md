# q01–q40 answer audit

This audit tracks the 40 development questions in `eval/questions.jsonl`, using the default BM25 retriever, top five chunks, and extractive selector. The labels start from the user's original q01–q40 grades. The q02 rerun changes only q02 from Partial to Complete; the q03 rerun changes only q03 from Wrong to Complete; the q01 rerun changes only q01 from Abstained to Complete; the q07 rerun changes only q07 from Wrong to Complete. The filename rerun changes q08 and q14 from Wrong to Complete; the method rerun changes q19 from Abstained to Complete; the hook rerun changes q13 from Partial to Complete; the list rerun changes q39 from Abstained to Complete; the nearby-evidence rerun changes q05 from Abstained to Complete; the conditional-outcome rerun changes only q18 from Wrong to Complete; the multi-string annotation rerun changes only q22 from Partial to Complete. These are semantic answer labels, distinct from the evidence-regex proxy.

| Audit | Complete | Partial | Wrong | Abstained |
|---|---:|---:|---:|---:|
| Original supplied baseline | 15 | 5 | 14 | 6 |
| After import-order fix | 16 | 4 | 14 | 6 |
| After q03 selection fix | 17 | 4 | 13 | 6 |
| After q01 bound fix | 18 | 4 | 13 | 5 |
| After q07 syntax selection fix | 19 | 4 | 12 | 5 |
| After filename selection fix | 21 | 4 | 10 | 5 |
| After method selection fix | 22 | 4 | 10 | 4 |
| After hook selection fix | 23 | 3 | 10 | 4 |
| After list extraction fix | 24 | 3 | 10 | 3 |
| After nearby evidence fix | 25 | 3 | 10 | 2 |
| After conditional outcome fix | 26 | 3 | 9 | 2 |
| After multi-string annotation fix | 27 | 2 | 9 | 2 |

The original grades are: Complete q04, q06, q09, q10, q12, q15, q16, q17, q24, q26, q32, q34, q35, q37, q38; Partial q02, q13, q22, q23, q36; Wrong q03, q07, q08, q11, q14, q18, q21, q25, q27, q29, q30, q31, q33, q40; Abstained q01, q05, q19, q20, q28, q39.

q02's top-ranked PEP 8 `Imports` chunk contains the entire ordered list: standard library, related third party, then local application/library specific imports. The previous two-sentence candidate window returned `Imports should be grouped in the following order: 1. Standard library imports. 2.` The selector now returns the whole numbered sequence, and a regression test asserts all three items and their order.

q03's PEP 20 abstract ranks first because it shares rare framing words such as “guiding” and “aphorisms.” The answer-bearing PEP 20 chunk ranks second and contains `Explicit is better than implicit.` The previous selector chose the abstract. The selection fix returns the exact aphorism, and a regression test asserts that answer.

q01's PEP 8 `Maximum Line Length` chunk ranks second and states `Limit all lines to a maximum of 79 characters.` The previous selector preferred an unrelated rank-one sentence sharing “line” and “style,” then abstained because “longest” was unseen and the overlap was low. The numeric-bound selection rule scores the full topic in each sentence, uses its section heading as additional context, and discounts a parenthetical scope that the question does not name. It distinguishes the 79-character general limit from PEP 8's 72-character docstring and comment limit; regression checks cover code, docstring, and comment lines plus an unrelated maximum question.

q07's PEP 380 abstract ranks first and describes delegation without naming its syntax. The rank-two `Proposal` chunk introduces `yield from <expr>` and explains how the delegating generator passes values to and from its caller. The previous selector chose the abstract because its words overlapped the question more strongly. The selector now gives an explicit code form more weight when a question asks for a named construct; a regression test requires both the syntax and the delegation explanation.

q08's rank-one PEP 405 `API` chunk lists environment placeholders and scored 1.925, while the answer-bearing `Specification` passage at rank four scored 0.781 under the previous overlap selector. A `Creating virtual environments` chunk at rank three also names `pyvenv.cfg`. The filename selector now checks that a code-formatted name is identified as a file and scores its sentence against the question's role terms. It returns `pyvenv.cfg`; a nearby regression case checks that the standard-library marker file is `os.py` instead.

The same filename rule changes q14 to `pyproject.toml`, supported by a retrieved PEP 517 `Build environment` passage stating that bootstrap requirements are specified in that file. The gold PEP 518 passage was still absent from the top five, so q14 retains `No` for the gold-document evidence hit metric despite its correct answer.

q19's rank-one PEP 257 docstring passage mentions the `__init__` constructor and scored 1.440 under the previous selector. PEP 557 `Specification` chunks at ranks two through four discuss generated methods without naming `__post_init__`. Its `post-init parameters` chunk at rank five names `__post_init__` as the last function called in the generated `__init__`, but its best answer-bearing window scored about 0.46. The selector chose the docstring passage, then rejected it for weak topic overlap and abstained. The method selector now compares method-name parts with the requested role and uses local passage context to break ties. It returns `__post_init__()` for q19; a regression check asks separately for the generated constructor and requires `__init__()`.

q13's rank-one PEP 517 `build_wheel` chunk starts with `def build_wheel(...)` and says it must build a `.whl` file. The old two-sentence selector scored a later metadata-handling window 2.288 versus 1.655 for the definition and its role, so it returned an incidental mention of `build_wheel` alongside the optional `prepare_metadata_for_build_wheel` hook. The hook selector now matches a retrieved section's defining signature and name to the requested role. It returns `build_wheel`; regression checks distinguish metadata preparation and sdist creation. The unchanged evidence regex requires `def build_wheel`, so the proxy still marks this correct direct answer as a miss.

q39's rank-one PEP 440 `Pre-releases` chunk contains a labelled code list for alpha, beta, and release candidate. The old selector scored the list introduction 2.127 and the window containing all examples 1.816, chose the introduction, then abstained because the question's phrase `in a version number` was absent from that passage. The list extractor now requires an annotated example for every stage named in the surrounding prose and returns `alpha: aN; beta: bN; release candidate: rcN`. A regression case confirms that a list missing the release-candidate example does not produce a partial answer.

q05's top five include a topical PEP 318 history chunk at rank three, but its `Why @?` section with the complete explanation ranked 161st by BM25. The previous selector preferred an unrelated PEP 440 `!` sentence, then abstained because `influenced` was unseen and its overlap was below 10. The selector now checks at most two adjacent chunks in the same PEP for a two-part character question. It requires the same symbol, topical term, and named influence plus a new detail in one supporting sentence. The answer identifies `@`, Javadoc comments, and Java 1.5 annotations; the regression test requires all four details.

q18's rank-one PEP 557 `Default factory functions` chunk led the old selector to the unrelated “initial value” sentence, scoring 4.925. The rank-five `Mutable default values` chunk states that a list default raises `TypeError` (old sentence score 0.296) and shows `field(default_factory=list)` as the remedy (old window score 0.765). For a “what happens if” question, the selector now matches the condition to its stated outcome and includes a remedy from the same retrieved section. The answer explicitly attributes `TypeError` to the checked-in PEP 557 snapshot; Python 3.12 instead raises `ValueError` for this case. The regression test requires the PEP's outcome and remedy and excludes the unrelated initial-value sentence.

q22's rank-one PEP 586 `Abstract` chunk shows only `Literal[4]`. The sentence selector also splits the flattened `x: Literal[4]` annotation at `x:`, leaving the answer unfinished. The PEP's `Shortening unions of literals` section contains a complete parameter annotation with several string values, but its chunk ranks 288th for q22. For questions about several string choices, the selector now takes the type construct from the first retrieved chunk and checks at most 64 chunks in that same PEP for a bracket-balanced parameter annotation whose values are all strings. It returns `mode: Literal["r", "w", "a", "x", "r+", "w+", "a+", "x+"]` with an explanation. The regression test requires that complete example. The 40-question rerun changed only q22; its evidence-regex proxy changes from false to true.

## Remaining failures

`Evidence hit` means one of the top five chunks from the gold PEP matches the question's evidence regex. It does not mean the selected answer uses that chunk.

| ID | Label | Evidence hit | Observed failure |
|---|---|---|---|
| q11 | Wrong | Yes | Discusses `await` grammar instead of the prohibition on `yield` in `async def`. |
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
| q36 | Partial | Yes | Gives the summary and blank-line structure but does not explicitly locate the summary on the first line. |
| q40 | Wrong | Yes | Returns pattern-binding prose instead of the rule prohibiting an unparenthesized standalone assignment expression. |

Among the 12 remaining partial or wrong answers, 9 had relevant evidence in the top five. The main unresolved issue is selection: a question-word overlap score often prefers topical or unrelated prose over the answer-bearing span. The three partial or wrong answers without an evidence hit (q21, q23, q25), plus the two remaining abstentions (q20, q28), need retrieval or question wording work.

The q02, q03, q01, q07, filename, method, hook, list, nearby-evidence, and conditional-outcome reruns' regex proxies report 16/40, 17/40, 18/40, 19/40, 21/40, 22/40, 22/40, 23/40, 24/40, and 24/40 evidence matches respectively. All have 34/40 gold-document retrieval hits. Regex matches do not establish completeness or correctness: q18's complete answer does not contain the proxy's exact phrase `mutable default`, and the proxy rejects q13's correct hook name because its pattern requires the `def` prefix.
