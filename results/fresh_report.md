# Frozen fresh-question evaluation

Questions and gold answers were saved and hashed before running the extractor. The question set was not changed after outputs were viewed. The extractor and PEP corpus also match their frozen hashes.

- Frozen at: `2026-12-16T15:49:58.827883+00:00`
- Questions SHA-256: `2151aebec124d95650f6d482c8a95a70385ff6dde53068e694870a7ddf4eebc2`
- Extractor SHA-256: `5b0858e998d9bac66af73803f9c72112a9b9f0caf2d1bffb83b97f2613f3145f`
- Corpus SHA-256: `38cb8bb088b8776b6e8cca1c52a072bc7be00c747cdeed1969746a691f07d38f`
- Path: default BM25, five retrieved chunks, current `answer_extractive`.
- Full gold records and support quotes: [`eval/fresh_questions.jsonl`](../eval/fresh_questions.jsonl).
- Full selected answers and all 125 retrieved passages: [`results/fresh_outputs.jsonl`](fresh_outputs.jsonl).
- Manual labels and individual reasons: [`results/fresh_grades.jsonl`](fresh_grades.jsonl).

## Results

| Measure | Answerable (20) | Unanswerable (5) |
|---|---:|---:|
| Gold-PEP evidence retrieved in top five | 17/20 | N/A |
| Reference regex matched by answer | 14/20 | N/A |
| Manually Complete | 12/20 | N/A |
| Manually Partial | 3/20 | N/A |
| Manually Wrong | 4/20 | 4/5 |
| Abstained | 1/20 | 1/5 |

A retrieval hit means a top-five passage from the gold PEP matched the reference regex. A regex match means only that the selected answer contained the regex; it is not a correctness grade. For unanswerable questions there is no gold PEP or evidence regex. The five unanswerable prompts ask for facts the checked-in PEPs do not specify.

Complete answers address every requested part and are supported by the checked-in PEP. Partial answers contain some correct relevant content but omit a required part. Wrong answers are unrelated, misleading, or unsupported. Abstained means exactly `NOT IN DOCUMENTS`.

## Frozen question set and manual grades

| ID | Gold PEP | Question | Expected answer | Grade | Hit@5 | Regex |
|---|---|---|---|---|---|---|
| f01 | pep-0008 | When wrapping an expression at a binary operator, which side of the operator may the line break fall on? | Either before or after the operator is permitted if the choice is locally consistent; breaking before is suggested for new code. | Complete | Yes | Yes |
| f02 | pep-0020 | How does the Zen of Python advise handling ambiguity? | Refuse the temptation to guess. | Abstained | Yes | No |
| f03 | pep-0257 | How do docstring processing tools treat common indentation on lines after the first? | They strip the common indentation determined by the least-indented nonblank later line, preserving relative indentation. | Complete | Yes | Yes |
| f04 | pep-0343 | When a with-block raises an exception, what does a true return from its exit method do? | It suppresses the exception. | Complete | Yes | Yes |
| f05 | pep-0380 | What does StopIteration.value contain when a generator ends? | Its first argument, or None if it has no arguments. | Partial | Yes | Yes |
| f06 | pep-0405 | What happens to system site-packages when a virtual environment enables include-system-site-packages? | System site directories are added after the virtual environment directories, so system packages can be imported but local packages take precedence. | Complete | Yes | Yes |
| f07 | pep-0440 | What epoch is assumed when a version identifier does not specify one? | Epoch 0. | Complete | Yes | Yes |
| f08 | pep-0484 | What operations may a type checker allow on a value typed Any? | All operations. | Complete | Yes | Yes |
| f09 | pep-0492 | What exception ends an asynchronous iteration? | StopAsyncIteration. | Complete | Yes | Yes |
| f10 | pep-0498 | How can an f-string include a literal brace in its resulting text? | Double the brace. | Complete | Yes | Yes |
| f11 | pep-0526 | Does writing only a variable annotation initialize that variable? | No. Omitting the initial value leaves it uninitialized; reading it can raise NameError. | Wrong | No | No |
| f12 | pep-0544 | Can a module satisfy a protocol without being a class? | Yes. A module is accepted when its public interface is compatible with the protocol. | Wrong | Yes | Yes |
| f13 | pep-0557 | What error is raised on assignment to a frozen dataclass instance? | FrozenInstanceError. | Wrong | Yes | No |
| f14 | pep-0572 | How does the precedence of := compare with comma and other operators? | It binds more tightly than a comma, but less tightly than other operators. | Partial | Yes | No |
| f15 | pep-0586 | Besides strings, which kinds of literal values may parameterize Literal at type-check time? | Literal integers, bytes, booleans, Enum values, and None are allowed. | Complete | Yes | Yes |
| f16 | pep-0589 | Why is assigning a director key to the Movie TypedDict rejected? | The director key is not declared in Movie, so the type checker flags it as an invalid key. | Complete | Yes | Yes |
| f17 | pep-0593 | What does get_type_hints do with Annotated extras when include_extras is left at its default? | It strips the extras because include_extras defaults to False. | Complete | Yes | Yes |
| f18 | pep-0612 | What do P.args and P.kwargs represent when a ParamSpec is split for a call? | P.args represents positional arguments, and P.kwargs represents keyword arguments. | Complete | Yes | Yes |
| f19 | pep-0634 | What name-binding rule must every branch of an OR pattern obey? | Every subpattern must bind the same set of names. | Wrong | No | No |
| f20 | pep-0654 | What happens to exceptions in a group that match no except-star clause? | The unmatched part of the group is propagated onward. | Partial | No | No |
| fu01 | None | Which pip release first supported building a project with an in-tree PEP 517 backend? | NOT IN DOCUMENTS | Wrong | N/A | N/A |
| fu02 | None | How many bytes of disk space does a newly created PEP 405 virtual environment occupy? | NOT IN DOCUMENTS | Abstained | N/A | N/A |
| fu03 | None | Which PyPI project first published an API annotated with PEP 586 Literal? | NOT IN DOCUMENTS | Wrong | N/A | N/A |
| fu04 | None | Which mypy release first implemented P.args and P.kwargs from PEP 612? | NOT IN DOCUMENTS | Wrong | N/A | N/A |
| fu05 | None | What is the default maximum number of traceback frames displayed for an ExceptionGroup in CPython? | NOT IN DOCUMENTS | Wrong | N/A | N/A |

## Non-complete answers

- **f02 — Abstained:** The aphorism is retrieved, but the answer is NOT IN DOCUMENTS.
- **f05 — Partial:** Mentions the first StopIteration argument, but discusses the yield-from result instead of StopIteration.value and omits the None case.
- **f11 — Wrong:** Selects a rejected proposal to initialize annotated variables; it does not answer that annotation alone leaves a variable uninitialized.
- **f12 — Wrong:** Describes implementing Protocol in typing, not a module satisfying a protocol. The regex match is a false positive.
- **f13 — Wrong:** Gives ValueError for a class definition condition rather than FrozenInstanceError on assignment.
- **f14 — Partial:** States that := binds more tightly than comma but omits that it binds less tightly than other operators.
- **f19 — Wrong:** Discusses capture-pattern binding, not the same-name rule for OR-pattern branches.
- **f20 — Partial:** Explains that later except-star clauses can match remaining exceptions, but omits propagation when none match.
- **fu01 — Wrong:** Provides build-frontend terminology but no pip release.
- **fu02 — Abstained:** Correctly returns NOT IN DOCUMENTS for the unspecified disk size.
- **fu03 — Wrong:** Discusses Literal type inference but gives no first PyPI project.
- **fu04 — Wrong:** Returns a truncated P.args/P.kwargs annotation, not a mypy release.
- **fu05 — Wrong:** Discusses traceback links, not a default frame-count limit.

## Carryover from development fixes

- The new line-break, context-manager exception, and Literal legal-value questions are Complete. These are different questions from development examples.
- The new Zen aphorism question abstains although its gold passage ranks first. The earlier aphorism fix did not carry to this wording.
- The frozen-dataclass error question returns a different error despite a retrieval hit; the earlier dataclass consequence fix does not cover it.
- The Literal legal-value question is Complete, but it does not exercise the multi-string follow-up rule. A direct retest of that rule would duplicate or paraphrase development q22.
- The protocol-module answer is Wrong despite a regex match. The regex proxy overstates correctness on this case.
- No extractor rules were changed for this evaluation.
