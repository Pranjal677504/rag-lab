# What failed and why

RAG Lab answers questions over 30 checked-in Python Enhancement Proposals. It splits the documents into overlapping passages, retrieves five with BM25, and selects an extractive answer or abstains. The Fresh2 evaluation fixed 20 answerable and five unanswerable questions against a pinned extractor before running it.

| Fresh2 measure | Result |
|---|---:|
| Gold evidence in the top five | 17/20 (85%) |
| Factual claims supported by the retrieved passages | 55/56 (98.2%) |
| Answerable questions graded Complete | 5/20 |
| Correct abstentions on unanswerable questions | 3/5 |

**Retrieval missed the needed passage twice.** For example, the top-five passages omitted the rule that a TypeVarTuple must be unpacked. The regex counted a third miss because it expected “regular dictionary” for the TypedDict runtime question, while the top-ranked passage said “ordinary dictionary.” Manual inspection found answer-bearing evidence for 18/20. [Failure review](results/fresh2_failure_triage.md)

**Answer selection often chose a neighboring rule.** For `name` in `dynamic`, PEP 621 requires the build backend to raise an error. The answer instead quoted the rule for a field declared both statically and dynamically. Its claim was supported, and the broad regex gave it credit, but it missed the requested rule. Across Fresh2, only 5 of 20 answerable responses were complete despite a high claim support rate.

**Chunk boundaries could hide qualifiers.** One passage says duplicate mapping-pattern keys raise `ValueError`. Another retrieved passage specifies a syntax error when all keys are literals. The selected answer repeated the general wording and missed the exception. That claim was graded unsupported across the five passages.

**Abstention still let topical answers through.** Asked for a mypy command-line flag, the extractor returned TypedDict runtime details. Three of five unanswerable questions received correct abstentions.

The claim score comes from one manual review of the saved passages. The 18 labeled judge cases separately probe whether an automated judge recognizes support. The lexical judge got 10 right and missed all four paraphrases. Future evaluation should measure both claim support and coverage of the requested facts on new questions, with particular attention to answers that need a qualifier from another passage.

[Retrieval and faithfulness results](results/fresh2_faithfulness.md) · [Per-question correctness review](results/fresh2_frozen_report.md)

## Fresh4 first-run comparison

The frozen Fresh4 run gave both selectors the same BM25 top-five passages for each question. The gold PEP appeared in the top five for **20/20** answerable questions. [The Fresh4 report](results/fresh4_report.md) grades the saved raw answers and lists every improvement and regression.

| Fresh4 measure | Baseline (default) | `--evidence-coverage` (experimental) |
|---|---:|---:|
| Answerable: Complete / Partial / Wrong / Abstained | 10 / 4 / 6 / 0 | 0 / 0 / 3 / 17 |
| Correct unanswerable abstentions | 2/5 | 5/5 |
| Returned answers with passage-supported factual claims | 23/23 | 3/3 |

The last row counts **answers** whose literal factual claims are supported by their five saved passages. It is separate from Fresh2's **55/56 claim-level faithfulness** score, which grades individual factual claims. Passage support does not establish that a reply answers the question: Fresh4's experimental selector returned three supported but wrong or off-topic answers.

The baseline remains the default because it produced ten Complete answers and no answerable abstentions, while the experimental selector produced no Complete answers and abstained on 17 answerable questions. The experimental selector correctly abstained on all five unanswerable questions, compared with two for the baseline, but that gain did not offset its missed supported answers. The `--evidence-coverage` option remains available for further testing. [Saved Fresh4 outputs](results/fresh4_outputs.jsonl)
