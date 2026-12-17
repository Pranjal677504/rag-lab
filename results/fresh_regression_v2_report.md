# Seen-question regression check (v2)

These frozen questions informed the fixes. This is a **seen-question regression check**, not a new heldout or generalization score.

- Frozen questions SHA-256: `2151aebec124d95650f6d482c8a95a70385ff6dde53068e694870a7ddf4eebc2` (verified)
- PEP corpus SHA-256: `38cb8bb088b8776b6e8cca1c52a072bc7be00c747cdeed1969746a691f07d38f` (verified)
- Current extractor SHA-256: `e0422920c70fbc354c0f6bdd5f27dd0b01f81f2d070e376b92005e9545a0f761`
- First replay outputs SHA-256: `1cbd3a3b1ff9c3169b2e263203a6f9f8a530243c0693e78a9d0f398edb8242e5`
- Path: BM25 top five and current extractive selector.
- First replay: [`fresh_regression_outputs.jsonl`](fresh_regression_outputs.jsonl).
- V2 answers and passages: [`fresh_regression_v2_outputs.jsonl`](fresh_regression_v2_outputs.jsonl).

## First replay versus v2

| Measure | First replay | V2 |
|---|---:|---:|
| Answerable gold-PEP evidence in top five | 17/20 | 17/20 |
| Answerable regex evidence in answer | 14/20 | 20/20 |
| Answerable abstentions | 1/20 | 0/20 |
| Correct unanswerable abstentions | 5/5 | 5/5 |
| Answerable manually Complete | 12/20 | 20/20 |
| Answerable manually Partial | 3/20 | 0/20 |
| Answerable manually Wrong | 4/20 | 0/20 |
| Answerable manually Abstained | 1/20 | 0/20 |

Retrieval hits and regex matches are proxies, separate from manual answer grades. Unchanged answers carry their first-replay grades; changed answers were checked against the PEPs.

## Answer and passage comparison

| ID | Answer changed | First grade | V2 grade | Passages changed |
|---|---|---|---|---|
| f01 | No | Complete | Complete | No |
| f02 | Yes | Abstained | Complete | No |
| f03 | No | Complete | Complete | No |
| f04 | No | Complete | Complete | No |
| f05 | Yes | Partial | Complete | No |
| f06 | No | Complete | Complete | No |
| f07 | No | Complete | Complete | No |
| f08 | No | Complete | Complete | No |
| f09 | No | Complete | Complete | No |
| f10 | No | Complete | Complete | No |
| f11 | Yes | Wrong | Complete | No |
| f12 | Yes | Wrong | Complete | No |
| f13 | Yes | Wrong | Complete | No |
| f14 | Yes | Partial | Complete | No |
| f15 | No | Complete | Complete | No |
| f16 | No | Complete | Complete | No |
| f17 | No | Complete | Complete | No |
| f18 | No | Complete | Complete | No |
| f19 | Yes | Wrong | Complete | No |
| f20 | Yes | Partial | Complete | No |
| fu01 | No | Abstained | Abstained | No |
| fu02 | No | Abstained | Abstained | No |
| fu03 | No | Abstained | Abstained | No |
| fu04 | No | Abstained | Abstained | No |
| fu05 | No | Abstained | Abstained | No |

Changed answers: **f02, f05, f11, f12, f13, f14, f19, f20**. The other 17 answers are unchanged.
Changed retrieved-passage lists: **none** (0/25).

## Changed answers and source review

### f02 — Complete

How does the Zen of Python advise handling ambiguity?

- First replay: NOT IN DOCUMENTS
- V2: In the face of ambiguity, refuse the temptation to guess.
- Review: Gives the PEP 20 aphorism about ambiguity. [Source](../data/pep-0020.rst#L34).

### f05 — Complete

What does StopIteration.value contain when a generator ends?

- First replay: Otherwise, GeneratorExit is raised in the delegating generator. * The value of the ``yield from`` expression is the first argument to the ``StopIteration`` exception raised by the iterator when it terminates.
- V2: For convenience, the ``StopIteration`` exception will be given a ``value`` attribute that holds its first argument, or None if there are no arguments.
- Review: Defines the attribute as the first argument, or None without arguments. [Source](../data/pep-0380.rst#L119).

### f11 — Complete

Does writing only a variable annotation initialize that variable?

- First replay: - **Store variable annotations also in function scope:** The value of having the annotations available locally is just not enough to significantly offset the cost of creating and populating the dictionary on *each* function call. - **Initialize variables annotated without assignment:** It was proposed on python-ideas to initialize ``x`` in ``x: int`` to ``None`` or to an additional special constant like Javascript's ``undefined``.
- V2: No. Omitting the initial value leaves the variable uninitialized. Reading it at module scope can raise NameError.
- Review: Says no: the name remains uninitialized and a module-level read raises NameError. [Source](../data/pep-0526.rst#L190).

### f12 — Complete

Can a module satisfy a protocol without being a class?

- First replay: The runtime implementation could be done in pure Python without any effects on the core interpreter and standard library except in the ``typing`` module, and a minor update to ``collections.abc``: * Define class ``typing.Protocol`` similar to ``typing.Generic``.
- V2: Yes. A module object is accepted where a protocol is expected if the public interface of the given module is compatible with the expected protocol.
- Review: States that a module's public interface must be compatible with the protocol. [Source](../data/pep-0544.rst#L820).

### f13 — Complete

What error is raised on assignment to a frozen dataclass instance?

- First replay: This emulates read-only frozen instances. If either ``__getattr__`` or ``__setattr__`` is defined in the class, then ``ValueError`` is raised.
- V2: FrozenInstanceError
- Review: Names the error raised by generated setters on a frozen instance. [Source](../data/pep-0557.rst#L441).

### f14 — Complete

How does the precedence of := compare with comma and other operators?

- First replay: While this behaviour would be convenient in many situations, it is also harder to explain than "the := operator behaves just like the assignment statement", and as such, the precedence for ``:=`` has been made as close as possible to that of ``=`` (with the exception that it binds tighter than comma).
- V2: The ``:=`` operator groups more tightly than a comma in all syntactic positions where it is legal, but less tightly than all other operators, including ``or``, ``and``, ``not``, and conditional expressions (``A if C else B``).
- Review: Includes both the comma and other-operator precedence relations. [Source](../data/pep-0572.rst#L344).

### f19 — Complete

What name-binding rule must every branch of an OR pattern obey?

- First replay: A capture pattern always succeeds. It binds the subject value to the name using the scoping rules for name binding established for the walrus operator in :pep:`572`. (Summary: the name becomes a local variable in the closest containing function scope unless there's an applicable ``nonlocal`` or ``global`` statement.) In a given pattern, a given name may be bound only once.
- V2: Each subpattern must bind the same set of names.
- Review: States the equal name-set requirement for every OR subpattern. [Source](../data/pep-0634.rst#L219).

### f20 — Complete

What happens to exceptions in a group that match no except-star clause?

- First replay: In a traditional ``try-except`` statement there is only one exception to handle, so the body of at most one ``except`` clause executes; the first one that matches the exception. With the new syntax, an ``except*`` clause can match a subgroup of the exception group that was raised, while the remaining part is matched by following ``except*`` clauses.
- V2: If not all exceptions in an exception group were matched by the ``except*`` clauses, the remaining part of the group is propagated on:
- Review: States that the remaining unmatched part propagates on. [Source](../data/pep-0654.rst#L642).
