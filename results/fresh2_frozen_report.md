# Fresh2 frozen extractive review

This report grades the saved [Fresh2 answers and five passages per question](fresh2_frozen_outputs.jsonl) against the checked-in PEP support. The extractor was not rerun for this review. Individual reasons are also in [fresh2_frozen_grades.jsonl](fresh2_frozen_grades.jsonl).

- Checkout: detached `4610b45`.
- Frozen question SHA-256: `5d01d48edba474447fcc3ad4018422218aba0bb3efb7bab89c31c9cb1afab821` (matched).
- Frozen extractor SHA-256: `e0422920c70fbc354c0f6bdd5f27dd0b01f81f2d070e376b92005e9545a0f761` (matched).
- Frozen corpus SHA-256: `38cb8bb088b8776b6e8cca1c52a072bc7be00c747cdeed1969746a691f07d38f` (matched).
- Output alignment: 25 question IDs in frozen order, with five retrieved passages for each answer.

## Summary

| Measure | Result |
|---|---:|
| Answerable manually Complete | 5/20 |
| Answerable manually Partial | 1/20 |
| Answerable manually Wrong | 12/20 |
| Answerable manually Abstained | 2/20 |
| Unanswerable correct abstentions | 3/5 |
| Unanswerable unsupported answers | 2/5 |
| Answerable gold-PEP evidence retrieved in top five | 17/20 |
| Answerable answer regex matches | 6/20 |

**Retrieval hits and regex matches are proxies, separate from manual correctness.** A retrieval hit means a top-five passage from the gold PEP matched the frozen evidence regex. A regex match means the answer text matched that regex. Neither establishes that the answer addresses every part of the question. Complete requires all requested parts; Partial gives a supported part without a conflicting claim; Wrong misses the requested fact or states an incorrect rule; Abstained is the exact `NOT IN DOCUMENTS` response.

The regex match for **f2a16 is a false positive**. Its answer contains an error rule for metadata specified both statically and dynamically, so it matches the broad `raise an error` regex. [PEP 621](../data/pep-0621.rst) states a different, unconditional rule for `name` in `dynamic`, which the answer does not give. The other five regex-matched answers are manually Complete.

## Answerable questions

| ID | Manual grade | Retrieval hit | Regex match | Review against checked-in PEP support |
|---|---|---|---|---|
| f2a01 | Wrong | No | No | [PEP 318](../data/pep-0318.rst) says application is bottom to top; the answer only discusses stacked syntax. |
| f2a02 | Wrong | Yes | No | [PEP 380](../data/pep-0380.rst) calls the subiterator's close method if present, then raises GeneratorExit after success; the answer gives a design debate. |
| f2a03 | Wrong | Yes | No | [PEP 405](../data/pep-0405.rst) defines `home` as the directory of the creating Python executable; the answer only explains file scanning. |
| f2a04 | Wrong | Yes | No | [PEP 440](../data/pep-0440.rst) places a post-release after its release and before the next; the answer discusses developmental releases. |
| f2a05 | Complete | Yes | Yes | [PEP 484](../data/pep-0484.rst) says cast returns the value unchanged without runtime checking or conversion; the answer states both. |
| f2a06 | Partial | Yes | No | [PEP 498](../data/pep-0498.rst) maps `!s`, `!r`, and `!a` to str, repr, and ascii before format; the answer gives the mappings but omits when they occur. |
| f2a07 | Complete | Yes | Yes | [PEP 526](../data/pep-0526.rst) says local annotations are not evaluated; the answer states that. |
| f2a08 | Wrong | Yes | No | [PEP 544](../data/pep-0544.rst) cites transitivity of subtyping; the answer discusses a different protocol rule. |
| f2a09 | Wrong | Yes | No | [PEP 557](../data/pep-0557.rst) adds own fields after base fields and lets derived definitions override; the answer describes `make_dataclass`. |
| f2a10 | Wrong | Yes | No | [PEP 572](../data/pep-0572.rst) binds the target in the containing scope; the answer discusses a separate comprehension restriction. |
| f2a11 | Wrong | Yes | No | [PEP 585](../data/pep-0585.rst) shows TypeError for both calls with `list[str]`; the answer provides a workaround using `__origin__`. |
| f2a12 | Wrong | No | No | [PEP 589](../data/pep-0589.rst) says TypedDict values are regular dictionaries at runtime; the answer discusses `isinstance` tests. |
| f2a13 | Complete | Yes | Yes | [PEP 593](../data/pep-0593.rst) puts innermost annotation metadata first; the answer states that. |
| f2a14 | Abstained | Yes | No | [PEP 604](../data/pep-0604.rst) says union member order does not affect equality, but the answer abstains. |
| f2a15 | Complete | Yes | Yes | [PEP 612](../data/pep-0612.rst) says `Concatenate[X, Y, P]` prepends two positional-only parameters to P; the answer includes that rule. |
| f2a16 | Wrong | Yes | Yes | [PEP 621](../data/pep-0621.rst) forbids `name` in `dynamic`; the answer gives the different static-and-dynamic duplication rule. **Regex false positive.** |
| f2a17 | Wrong | Yes | No | [PEP 634](../data/pep-0634.rst) distinguishes all-literal SyntaxError from runtime ValueError; the answer incorrectly generalizes ValueError. |
| f2a18 | Abstained | No | No | [PEP 646](../data/pep-0646.rst) says TypeVarTuple must be unpacked with a star, but the answer abstains. |
| f2a19 | Wrong | Yes | No | [PEP 654](../data/pep-0654.rst) makes mixed `except` and `except*` a SyntaxError; the answer discusses clause independence. |
| f2a20 | Complete | Yes | Yes | [PEP 655](../data/pep-0655.rst) maps Required and NotRequired to `__required_keys__` and `__optional_keys__`; the answer states both. |

## Unanswerable questions

These have no gold PEP or evidence regex, so retrieval-hit and regex-match counts do not apply.

| ID | Manual grade | Reason |
|---|---|---|
| f2u01 | Correct abstention | No checked-in PEP gives the requested measured CPython peak-memory byte count; the answer abstains. |
| f2u02 | Correct abstention | No checked-in PEP mandates a numeric timeout for a build backend hook; the answer abstains. |
| f2u03 | Correct abstention | No checked-in PEP names the CPython opcode for OR-pattern branch selection; the answer abstains. |
| f2u04 | Unsupported answer | The passage discusses post-releases of release candidates, not a sorting algorithm used by pip. |
| f2u05 | Unsupported answer | The passage describes TypedDict runtime key sets, not a mypy command-line flag. |
