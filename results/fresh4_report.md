# Fresh4 first-run offline comparison

This is the first run on the frozen Fresh4 set. Before importing either selector or retrieving, the run verified all four SHA-256 values in [`fresh4_freeze.json`](../eval/fresh4_freeze.json): questions `12b4c5950e2a2673655907ceb99f120b4076e6e440295d32f5d3b7b552d25ba2`, corpus `38cb8bb088b8776b6e8cca1c52a072bc7be00c747cdeed1969746a691f07d38f`, baseline `2197fe2fa5a948222957bd88ad9a8db1868e81e00eb7d37a5b645cec80c2f8df`, and candidate `e3b9e45341c5c4c1506152ef1c5f5c419f46f4e94ac02487cf9994f9b0671b9b`. All matched. BM25 retrieved five passages once per question, using 200-word chunks, 40-word overlap, and title prefixes; the identical ranked passages went to both fixed selectors. No API key was used.

Every raw answer, the five passages, and candidate evidence spans are preserved in [`fresh4_outputs.jsonl`](fresh4_outputs.jsonl) (SHA-256 `1cae9ce945aa5512676f3b4fc512b107dcabaf5470102b48d9c7e15a7bc7994e`). This report grades that saved first run; it does not rerun retrieval or either selector.

## Summary

Shared **gold-PEP retrieval hit@5 is 20/20** answerable questions. As a separate evidence proxy, the frozen regex also matches a saved top-five passage from the gold PEP for **20/20**. Neither proxy measures answer completeness.

| Measure | Baseline | Evidence-coverage candidate |
| --- | ---: | ---: |
| Complete answerable answers | 10/20 | 0/20 |
| Partial answerable answers | 4/20 | 0/20 |
| Wrong answerable answers | 6/20 | 3/20 |
| Answerable abstentions | 0/20 | 17/20 |
| Correct abstentions on unanswerable questions | 2/5 | 5/5 |
| Incorrect non-abstentions on unanswerable questions | 3/5 | 0/5 |
| Returned answers whose literal factual claims are supported by the saved five passages | 23/23 | 3/3 |

**Manual grading:** Complete covers every requested fact and condition in the frozen reference. Partial supplies at least one requested fact but omits another. Wrong misses the requested fact or uses the wrong condition or entity. Abstained is `NOT IN DOCUMENTS`. For source support, each returned answer's factual clauses were checked against only its five saved passages. This measures whether the stated claims occur or are entailed there, separately from whether they answer the question. The baseline's `f4a07` answer adds “According to PEP 492” to a sentence in saved rank 2; the claim is supported. The candidate's `f4a09` answer is a real rank-4 statement about `get_requires_for_build_wheel`, but as a response it wrongly suggests that `prepare_metadata_for_build_wheel` returns that dependency list. All three candidate returned answers are therefore passage-backed yet Wrong for the requested fact.

## Per-question grades

| ID | Baseline | Candidate | Change and reason |
| --- | --- | --- | --- |
| f4a01 | Complete | Abstained | **Regression.** Baseline gives the mandatory trailing comma for a one-element tuple. |
| f4a02 | Complete | Abstained | **Regression.** Baseline includes usage-message purpose and all requested script-docstring details. |
| f4a03 | Partial | Abstained | **Regression.** Baseline gives the Python 2.6 rule but does not state that Python 2.5 requires the future statement. |
| f4a04 | Partial | Wrong | **Regression.** Baseline hints at the base-installation prefix but omits both named assignments. Candidate selects the opposite, no-`home` case, where the prefixes are equal. |
| f4a05 | Wrong | Abstained | **Safety improvement.** Baseline explains a `.post2` spelling, not an omitted numeral normalizing to `.post0`. |
| f4a06 | Complete | Abstained | **Regression.** Baseline says to use a string literal resolved later. |
| f4a07 | Complete | Abstained | **Regression.** Baseline gives `RuntimeWarning` when an unawaited native coroutine is garbage collected. |
| f4a08 | Complete | Abstained | **Regression.** Baseline distinguishes compile-time regular-string from run-time f-string concatenation. |
| f4a09 | Wrong | Wrong | Unchanged grade. Baseline describes creating `.dist-info`, not the hook's return value. Candidate selects another hook's dependency-list return. |
| f4a10 | Complete | Abstained | **Regression.** Baseline says a parenthesized name is an expression, not a simple name. |
| f4a11 | Wrong | Abstained | **Safety improvement.** Baseline stops at a fragment defining a non-data protocol and gives neither runtime-check rule. |
| f4a12 | Wrong | Wrong | Unchanged grade. Baseline repeats that `InitVar` is a pseudo-field without its three effects. Candidate only says `__post_init__()` is called, without connecting it to `InitVar`. |
| f4a13 | Wrong | Abstained | **Safety improvement.** Baseline stops before giving the dict-comprehension key/value order. |
| f4a14 | Complete | Abstained | **Regression.** Baseline covers parameter erasure and lack of runtime operation checking. |
| f4a15 | Complete | Abstained | **Regression.** Baseline gives the flattened `Literal` equivalence. |
| f4a16 | Complete | Abstained | **Regression.** Baseline lists instance, class, static methods, and properties. |
| f4a17 | Wrong | Abstained | **Safety improvement.** Baseline describes scanning metadata of interest, not ignoring unknown metadata and using the underlying type. |
| f4a18 | Partial | Abstained | **Regression.** Baseline gives the error for using both `file` and `text` but omits the error for missing `content-type`. |
| f4a19 | Partial | Abstained | **Regression.** Baseline says positional patterns become keyword patterns but omits the `__match_args__` mapping and too-many-patterns error. |
| f4a20 | Complete | Abstained | **Regression.** Baseline explains why a `TypeVarTuple` cannot be split. |
| f4u01 | Incorrect answer | Correct abstention | **Improvement.** Docstring indentation does not give a maximum character count. |
| f4u02 | Incorrect answer | Correct abstention | **Improvement.** Directory creation does not specify a checksum algorithm. |
| f4u03 | Correct abstention | Correct abstention | Unchanged; no millisecond deadline is specified. |
| f4u04 | Correct abstention | Correct abstention | Unchanged; no fixed positional-subpattern upper bound is specified. |
| f4u05 | Incorrect answer | Correct abstention | **Improvement.** A comment about a final attribute is not a mandated runtime exception. |

The candidate improves four answerable cases by trading Wrong answers for abstentions and fixes three unanswerable false answers. It regresses on ten baseline Complete and four baseline Partial answers; two answerable cases remain Wrong under both selectors. These comparisons use individual question grades, not aggregate scores alone.

## Submission recommendation

**Submit the baseline as the default.** It has **10 Complete answers versus 0** for the candidate, and **0 answerable abstention errors versus 17**. The candidate is safer on the five unanswerable questions (5/5 correct abstentions versus 2/5), but its abstention rate discards too many supported answers on this frozen set. Keep the candidate opt-in for further development; this first-run score is for the pinned selectors only.
