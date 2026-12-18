# Fresh2 as-frozen failure triage

This review uses only the saved [answers and top-five passages](fresh2_frozen_outputs.jsonl), the [frozen questions](../eval/fresh2_questions.jsonl), and the checked-in PEP text. The saved outputs match the detached frozen checkout byte-for-byte; the question and corpus hashes match `eval/fresh2_freeze.json`. Selector observations refer to `raglab.py` at **commit `4610b45`** (`git show 4610b45:raglab.py`), not current main. No extractor was run for this triage.

An **answer-bearing passage** directly states the requested fact or rule. Its presence below was checked in the saved passage text, independently of the frozen evidence regex. Rank numbers refer to the saved top five.

## Answerable failures

| ID | Grade | Answer-bearing PEP passage | Saved rank | Primary failure |
|---|---|---|---:|---|
| f2a01 | Wrong | [PEP 318, line 252](../data/pep-0318.rst): lower decorator applies first, bottom to top. | Absent | **Missing retrieval.** The retrieved PEP 318 chunks discuss decorator placement and syntax, not application order; the answer instead uses a PEP 614 aside about stacked decorators. |
| f2a02 | Wrong | [PEP 380, line 101](../data/pep-0380.rst): close the subiterator if possible, then raise GeneratorExit after successful close. | 4 | **Wrong passage selected.** Rank 1 recounts a design debate rather than the final rule at rank 4. |
| f2a03 | Wrong | [PEP 405, line 83](../data/pep-0405.rst): `home` gives the directory of the Python executable used to create the environment. | 2 | **Wrong span selected.** Rank 2 contains the rule, but the answer selects its earlier sentence about finding and scanning `pyvenv.cfg`. |
| f2a04 | Wrong | [PEP 440, line 310](../data/pep-0440.rst): a post-release follows its release and precedes the next. | 4 | **Wrong passage selected.** Rank 1 covers developmental-release ordering instead. |
| f2a06 | Partial | [PEP 498, line 207](../data/pep-0498.rst): `!s`, `!r`, and `!a` call str, repr, and ascii before format. | 2 | **Incomplete multi-part answer.** The selected rank-1 passage gives the conversions but omits their timing. |
| f2a08 | Wrong | [PEP 544, line 1077](../data/pep-0544.rst): ordinary-class inheritance is prohibited to preserve transitivity of subtyping. | 2 | **Wrong passage selected.** Rank 1 describes explicit subclassing rules without the rationale. |
| f2a09 | Wrong | [PEP 557, line 458](../data/pep-0557.rst): own fields follow base fields, and derived definitions override repeated names. | 4 | **Wrong passage selected.** Rank 1 describes the `make_dataclass` helper. |
| f2a10 | Wrong | [PEP 572, line 243](../data/pep-0572.rst): a comprehension assignment expression binds in the containing scope. | 2 | **Wrong passage selected.** Rank 1 describes a separate restriction on comprehension targets and lambdas. |
| f2a11 | Wrong | [PEP 585, line 179](../data/pep-0585.rst): both calls with `list[str]` raise TypeError. | 3 | **Wrong passage selected.** The answer offers the `__origin__` workaround from rank 2 instead of the requested outcome. |
| f2a12 | Wrong | [PEP 589, line 218](../data/pep-0589.rst): a TypedDict call returns an ordinary dictionary; [line 152](../data/pep-0589.rst) says its runtime type is `dict`. | 1, 2 | **Wrong span selected.** The answer takes the `isinstance` limitation from rank 1, despite direct runtime-type evidence at ranks 1 and 2. **The retrieval regex is a false negative here.** |
| f2a14 | Abstained | [PEP 604, line 94](../data/pep-0604.rst): union member order does not affect equality. | 1 | **False abstention.** The direct rule is in the first saved passage, but the pinned selector returns `NOT IN DOCUMENTS`. |
| f2a16 | Wrong | [PEP 621, line 437](../data/pep-0621.rst): listing `name` in `dynamic` requires an error. | 1 | **Wrong span selected.** The answer chooses a nearby, different rule about a field specified both statically and dynamically. Its answer regex match is a **false positive**. |
| f2a17 | Wrong | [PEP 634, line 431](../data/pep-0634.rst): all-literal duplicate mapping keys cause a syntax error; other duplicates raise ValueError at runtime. | 2 | **Incorrect multi-part answer.** Rank 1 states ValueError generally, and the answer omits and contradicts the all-literal branch. |
| f2a18 | Abstained | [PEP 646, line 249](../data/pep-0646.rst): TypeVarTuple must be unpacked with a leading star. | Absent | **Missing retrieval.** The saved PEP 646 hits concern other tuple rules; none states the mandatory unpacking rule, so the answer abstains. |
| f2a19 | Wrong | [PEP 654, line 1032](../data/pep-0654.rst): mixing `except` and `except*` in one `try` is a SyntaxError. | 1 | **Wrong span selected.** Rank 1 contains the prohibition, but the answer uses nearby prose about clause independence. |

## Grouped counts

| Primary cause among 15 answerable failures | Count | IDs |
|---|---:|---|
| Answer-bearing evidence absent from saved top five | 2 | f2a01, f2a18 |
| Wrong passage or answer span despite available evidence | 10 | f2a02, f2a03, f2a04, f2a08, f2a09, f2a10, f2a11, f2a12, f2a16, f2a19 |
| Incomplete or incorrect multi-part answer | 2 | f2a06, f2a17 |
| False abstention despite available evidence | 1 | f2a14 |

Across all 20 answerable questions, **18/20 saved top-five lists contain answer-bearing evidence**. The frozen regex retrieval proxy reports **17/20**, because f2a12's direct dictionary evidence does not match its frozen support regex. The answer regex proxy reports **6/20**; f2a16 is its false positive. These proxies are separate from the saved manual result of **5/20 Complete**.

## Unsupported answers to unanswerable questions

| ID | Classification | Why unsupported |
|---|---|
| f2u04 | Wrong entity type from topic overlap | The selected PEP 440 passage discusses post-releases of release candidates; it does not identify a sorting algorithm used by pip. |
| f2u05 | Wrong entity type from topic overlap | The selected PEP 655 passage describes TypedDict runtime key sets; it does not identify a mypy command-line flag. |

The other three unanswerable questions received correct abstentions.

## One general change to test later

Replace the pinned selector's generic top-five passage winner with an **evidence-coverage step**: score short source spans by whether they explicitly answer the requested relation and entity type, require every part of a multi-part question to be covered, and abstain when no supported span covers the request. At commit `4610b45`, the fallback scores token overlap with a rank penalty and then applies overlap-based abstention gates (`raglab.py`, lines 704–756); this explains how topical but wrong spans can beat direct rules and how an available rule can still be rejected. Evidence coverage targets the ten wrong-span cases, two multi-part cases, f2a14, and both unsupported unanswerable outputs. It does not by itself solve the two missing-retrieval cases.

Test this proposed change in a separate development checkout using synthetic documents with (1) a high-overlap distractor ahead of a direct rule, (2) adjacent but distinct rules in one passage, (3) two-part questions with one and both parts supported, (4) a direct rule that must not trigger abstention, and (5) topic overlap without the requested entity type. Run existing tests and a newly frozen prospective set only after implementation. Keep commit `4610b45` and the Fresh2 outputs, grades, and score unchanged; Fresh2 remains a diagnostic seen by the developer, not a new score for the changed selector.
