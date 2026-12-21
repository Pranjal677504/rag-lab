# Fresh3 first-run comparison

This is the first offline comparison on the frozen Fresh3 questions. Before importing either selector or retrieving passages, the run verified all four SHA-256 values in `eval/fresh3_freeze.json`: questions `7b398018a5fc68cb8d0eb0758e128c370ac0fbad50ac3cdfed3400c1ce6b3d77`, corpus `38cb8bb088b8776b6e8cca1c52a072bc7be00c747cdeed1969746a691f07d38f`, `raglab.py` `2197fe2fa5a948222957bd88ad9a8db1868e81e00eb7d37a5b645cec80c2f8df`, and `evidence_coverage.py` `dbec15c7b3d9141cb2c220603ec0cadf128353e1e8cebc48ad70b8dd5cd649c6`. All matched. The run used BM25, 200-word chunks, 40-word overlap, title prefixes, and five passages. It retrieved once per question and supplied the identical ranked list to both selectors. No API key was used.

The raw first-run answers, all five passages per question, and candidate evidence spans are preserved in [`fresh3_outputs.jsonl`](fresh3_outputs.jsonl) (SHA-256 `68589dfe1d620d75a0653e115cceda3b92b800ec53c582ca67229ff03fbb9ac8`). This report grades those saved outputs; it does not rerun either selector.

## Summary

Shared retrieval hit@5 is **18/20** answerable questions. This counts whether a passage from the gold PEP was retrieved, not whether the answer-bearing passage was present. The misses are `f3a07` and `f3a18`.

| Measure | Baseline | Evidence-coverage candidate |
| --- | ---: | ---: |
| Complete answerable answers | 8/20 | 0/20 |
| Partial answerable answers | 4/20 | 0/20 |
| Wrong answerable answers | 7/20 | 0/20 |
| Answerable abstentions | 1/20 | 20/20 |
| Correct unanswerable abstentions | 2/5 | 4/5 |
| Non-abstaining answers with every factual claim supported by their saved five passages | 21/22 | 1/1 |

**Grading:** Complete covers every requested part and condition in the frozen reference; Partial gives a correct requested part but omits another or the needed consequence; Wrong does not answer the requested fact or gives a contradictory one; Abstained is `NOT IN DOCUMENTS`. On unanswerable questions, a non-abstention is an incorrect answer even if the passage supports some unrelated statement. For faithfulness, each factual assertion in a non-abstaining answer was checked against only that question's five saved passages. The support column below gives passage ranks when all its claims are supported; `no` identifies a claim absent from those passages. Claim support and answer correctness are separate measures. An abstention makes no factual claim and is excluded from the claim-support denominator.

## Per-question grades

| ID | Gold PEP in top five? | Baseline | Candidate | Claim support (baseline; candidate) | Reason and change |
| --- | :---: | --- | --- | --- | --- |
| f3a01 | Yes | Complete | Abstained | rank 1; — | Two blank lines for top-level definitions and one for methods are both in the baseline answer. **Regression: correct → abstained.** |
| f3a02 | Yes | Complete | Abstained | rank 1; — | The exception “unless explicitly silenced” is included. **Regression: correct → abstained.** |
| f3a03 | Yes | Complete | Abstained | rank 1; — | The package-docstring sentence lists modules and subpackages; surrounding module/function advice is extra but supported. **Regression: correct → abstained.** |
| f3a04 | Yes | Complete | Abstained | rank 1; — | Both normal-completion `None` arguments and exception type/value/traceback are present. **Regression: correct → abstained.** |
| f3a05 | Yes | Partial | Abstained | rank 1; — | Only non-`None` → `send()` appears; `None` → `__next__()` is missing. **Regression: partial → abstained.** |
| f3a06 | Yes | Complete | Abstained | rank 1; — | Activation prepends the venv `bin` or `Scripts` directory to PATH. **Regression: correct → abstained.** |
| f3a07 | No | Wrong | Abstained | rank 1; — | Baseline discusses local-version equality matching, not sort order. **Incorrect answer → abstention.** |
| f3a08 | Yes | Partial | Abstained | rank 1; — | The string/name equality is given; direct assignment of the call is not stated. **Regression: partial → abstained.** |
| f3a09 | Yes | Wrong | Abstained | rank 1; — | “Two new magic methods” names neither method nor its awaitable return. **Incorrect answer → abstention.** |
| f3a10 | Yes | Complete | Abstained | rank 1; — | Evaluated format expressions and dynamic width/precision are shown. **Regression: correct → abstained.** |
| f3a11 | Yes | Partial | Abstained | rank 1; — | `UnsupportedOperation` is identified; frontend fallback to a direct wheel build is missing. **Regression: partial → abstained.** |
| f3a12 | Yes | Wrong | Abstained | rank 1 (entailed); — | Baseline says where build dependencies are stored, but gives neither the default `requires` value nor the missing-fields error. **Incorrect answer → abstention.** |
| f3a13 | Yes | Wrong | Abstained | rank 1; — | Baseline selects a `Required`/`NotRequired` restriction, not the asked `ClassVar` static-versus-runtime rule. **Incorrect answer → abstention.** |
| f3a14 | Yes | Wrong | Abstained | rank 1; — | Baseline discusses protocol defaults generally but gives neither explicit-subclassing permission nor implicit-subtyping exclusion. **Incorrect answer → abstention.** |
| f3a15 | Yes | Partial | Abstained | rank 1; — | Baseline says `__hash__` depends on `eq` and `frozen`, but omits `None` and unhashability for the stated settings. **Regression: partial → abstained.** |
| f3a16 | Yes | Wrong | Abstained | rank 1; — | Baseline discusses another restriction and a lambda exception; it does not answer that named expressions are disallowed in the comprehension iterable. **Incorrect answer → abstention.** |
| f3a17 | Yes | Complete | Abstained | rank 1; — | Both `__origin__` and `__args__` are defined correctly. **Regression: correct → abstained.** |
| f3a18 | No | Abstained | Abstained | —; — | Neither selector answered; the gold PEP was absent from top five. Unchanged. |
| f3a19 | Yes | Wrong | Abstained | ranks 1/4; — | Baseline stops mid-sentence before metadata, nested structure, or retained exceptions. **Incorrect answer → abstention.** |
| f3a20 | Yes | Complete | Abstained | rank 1; — | The TypedDict-only restriction and type-checker enforcement are explicit. **Regression: correct → abstained.** |
| f3u01 | N/A | Incorrect answer | Correct abstention | rank 5; — | A `pyvenv.cfg` scanning rule does not identify a checksum environment variable. **Improved.** |
| f3u02 | N/A | Correct abstention | Correct abstention | —; — | Both abstain on the absent nesting-depth mandate. Unchanged. |
| f3u03 | N/A | Correct abstention | Incorrect answer | —; rank 3 | Gzipped tar format is in the passage, but no numeric compression level is prescribed. **Regression: correct abstention → incorrect answer.** |
| f3u04 | N/A | Incorrect answer | Correct abstention | ranks 1/2; — | Mapping-match behavior does not give a numeric upper limit. **Improved.** |
| f3u05 | N/A | Incorrect answer | Correct abstention | no; — | The two-opcode statement does not specify an operating-system signal and is absent from all five saved passages. **Improved; baseline faithfulness failure.** |

The candidate traded **seven incorrect answerable answers for abstentions** (`f3a07`, `f3a09`, `f3a12`–`f3a14`, `f3a16`, `f3a19`). It also abstained on **all eight questions the baseline answered completely** (`f3a01`–`f3a04`, `f3a06`, `f3a10`, `f3a17`, `f3a20`) and all four baseline Partial answers. For unanswerable questions, it corrected three unsupported responses but replaced one correct abstention with an unsupported answer. “Unsupported” here means unsupported **as an answer to the requested fact**; the `f3u03` candidate statement itself is faithfully copied from saved rank 3.
