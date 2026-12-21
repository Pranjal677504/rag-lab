"""Validate and summarize the claim review of the saved Fresh2 run."""

import hashlib
import json


def render_report(root):
    results = root / "results"
    review = json.loads((results / "fresh2_faithfulness_labels.json").read_text(encoding="utf-8"))
    outputs = (results / "fresh2_frozen_outputs.jsonl").read_bytes()
    if hashlib.sha256(outputs).hexdigest() != review["outputs_sha256"]:
        raise ValueError("Fresh2 saved outputs do not match the reviewed snapshot")

    records = [json.loads(line) for line in outputs.splitlines()]
    reviewed = [record for record in records if not record["abstained"]]
    labels = review["answers"]
    if set(labels) != {record["id"] for record in reviewed}:
        raise ValueError("Fresh2 labels must cover every non-abstaining answer")

    supported = claim_count = fully_supported = 0
    for record in reviewed:
        question_id = record["id"]
        passages = {item["rank"]: item["passage"] for item in record["retrieved_passages"]}
        claims = labels[question_id]
        if not claims:
            raise ValueError(f"{question_id}: expected at least one claim label")

        verdicts = []
        seen = set()
        for label in claims:
            claim, verdict = label["claim"], label["verdict"]
            if not claim.strip() or claim in seen or verdict not in {"supported", "unsupported"}:
                raise ValueError(f"{question_id}: invalid or duplicate claim label: {claim!r}")
            seen.add(claim)
            rank, quote = label["rank"], label["quote"]
            if not quote.strip() or quote not in passages.get(rank, ""):
                raise ValueError(f"{question_id}: quote is absent from saved passage {rank}")
            if verdict == "unsupported" and not label.get("reason", "").strip():
                raise ValueError(f"{question_id}: unsupported claim needs a reason")
            verdicts.append(verdict == "supported")
        supported += sum(verdicts)
        claim_count += len(verdicts)
        fully_supported += all(verdicts)

    answerable = [record for record in records if record["gold_doc"] is not None]
    unanswerable = [record for record in records if record["gold_doc"] is None]
    hits = sum(record["retrieval_hit"] for record in answerable)
    false_abstentions = sum(record["abstained"] for record in answerable)
    correct_abstentions = sum(record["abstained"] for record in unanswerable)

    return f"""# Fresh2 retrieval and answer faithfulness

Saved BM25 top-five run with the extractor frozen at `4610b45`.
Reproduce this table with `python evaluate.py --dataset fresh2`.

| Measure | Result |
|---|---:|
| Gold evidence hit@5 on answerable questions | {hits}/{len(answerable)} ({hits / len(answerable):.1%}) |
| Faithfulness across factual claims in returned answers | {supported}/{claim_count} ({supported / claim_count:.1%}) |
| Returned answers with every claim supported | {fully_supported}/{len(reviewed)} |
| Abstentions on answerable questions | {false_abstentions}/{len(answerable)} |
| Correct abstentions on unanswerable questions | {correct_abstentions}/{len(unanswerable)} |

Hit@5 uses the saved gold-PEP evidence flags. The manual review weighs each
distinct, complete factual claim equally and uses only the five passages saved
for that answer. It includes claims in replies to unanswerable questions and
complete assertions in code examples. It skips unfinished fragments, repeated
claims within an answer, and abstentions. A specific exception in the retrieved
context can invalidate a broader claim. The scoring command checks coverage
and verifies each review quote against its ranked passage.

The [claim labels](fresh2_faithfulness_labels.json) include the evidence for
each verdict. The [correctness review](fresh2_frozen_report.md) grades how well
answers address their questions. For example, f2a16 repeats a supported rule
about duplicate metadata but misses the requested rule for `name`.
"""
