# Post-fix regression check

These frozen questions informed the extractor fixes. This replay is a **post-fix regression check**, not a new heldout score.

- Frozen questions SHA-256: `2151aebec124d95650f6d482c8a95a70385ff6dde53068e694870a7ddf4eebc2` (verified)
- PEP corpus SHA-256: `38cb8bb088b8776b6e8cca1c52a072bc7be00c747cdeed1969746a691f07d38f` (verified)
- Current extractor SHA-256: `eb69f153678c49ea2dc2cd9a934b6f1f371115a3b24f72cda4330b665f727283`
- Path: BM25 top five and the current extractive selector.
- Original answers: [`fresh_outputs.jsonl`](fresh_outputs.jsonl); original grades: [`fresh_grades.jsonl`](fresh_grades.jsonl).
- New answers and all retrieved passages: [`fresh_regression_outputs.jsonl`](fresh_regression_outputs.jsonl).

## Before and after

| Measure | Frozen original | Post-fix replay |
|---|---:|---:|
| Answerable gold-PEP evidence in top five | 17/20 | 17/20 |
| Answerable regex evidence in answer | 14/20 | 14/20 |
| Answerable abstentions | 1/20 | 1/20 |
| Correct abstentions on unanswerable questions | 1/5 | 5/5 |
| Answerable manually Complete | 12/20 | 12/20 |
| Answerable manually Partial | 3/20 | 3/20 |
| Answerable manually Wrong | 4/20 | 4/20 |
| Answerable manually Abstained | 1/20 | 1/20 |

Retrieval hits and regex matches are separate proxies, not manual correctness grades. Unchanged answers retain their original manual grade; changed answers were reviewed against the checked-in PEPs.

## Answer comparison

| ID | Changed | Original grade | Post-fix grade |
|---|---|---|---|
| f01 | No | Complete | Complete |
| f02 | No | Abstained | Abstained |
| f03 | No | Complete | Complete |
| f04 | No | Complete | Complete |
| f05 | No | Partial | Partial |
| f06 | No | Complete | Complete |
| f07 | No | Complete | Complete |
| f08 | No | Complete | Complete |
| f09 | No | Complete | Complete |
| f10 | No | Complete | Complete |
| f11 | No | Wrong | Wrong |
| f12 | No | Wrong | Wrong |
| f13 | No | Wrong | Wrong |
| f14 | No | Partial | Partial |
| f15 | No | Complete | Complete |
| f16 | No | Complete | Complete |
| f17 | No | Complete | Complete |
| f18 | No | Complete | Complete |
| f19 | No | Wrong | Wrong |
| f20 | No | Partial | Partial |
| fu01 | Yes | Wrong | Abstained |
| fu02 | No | Abstained | Abstained |
| fu03 | Yes | Wrong | Abstained |
| fu04 | Yes | Wrong | Abstained |
| fu05 | Yes | Wrong | Abstained |

Changed IDs: **fu01, fu03, fu04, fu05**. The other 21 answers are unchanged.

## Changed answers and manual review

### fu01 — Abstained

Which pip release first supported building a project with an in-tree PEP 517 backend?

- Before: The actual building is done by each source tree's *build backend*. In a command like ``pip wheel some-directory/``, pip is acting as a build frontend.
- After: NOT IN DOCUMENTS
- Review: PEP 517 names pip 19.0 for its initial reference implementation, not the first pip release with in-tree backend support.

### fu03 — Abstained

Which PyPI project first published an API annotated with PEP 586 Literal?

- Before: is when setting fields in objects:: class MyObject: def __init__(self) -> None: # If a type checker infers MyObject.field has type Literal[3]... self.field = 3 m = MyObject() # ...this assignment would no longer type check m.field = 4 An alternative strategy that *does* maintain compatibility in every case would be to always assume expressions are *not* Literal types unless they are explicitly annotated otherwise. A type checker using this strategy would always infer that ``x`` is of type ``str`` in the first example above.
- After: NOT IN DOCUMENTS
- Review: No checked-in PEP names the first PyPI project to publish a Literal-annotated API; project names are only examples or references.

### fu04 — Abstained

Which mypy release first implemented P.args and P.kwargs from PEP 612?

- Before: Callable[P, int]) -> None: def inner(*args: P.args, **kwargs:
- After: NOT IN DOCUMENTS
- Review: PEP 612 defines P.args and P.kwargs but names no mypy release; the mypy 0.930 mention in PEP 655 concerns other types.

### fu05 — Abstained

What is the default maximum number of traceback frames displayed for an ExceptionGroup in CPython?

- Before: The list is constructed by the interpreter, which appends any frame from which it exits to the traceback of the 'current exception' if one exists. To support efficient appends, the links in a traceback's list of frames are from the oldest to the newest frame.
- After: NOT IN DOCUMENTS
- Review: PEP 654 explains ExceptionGroup tracebacks but states no default maximum traceback-frame count.
