"""Replay the frozen questions with the current extractor; keep the original run intact."""
import hashlib
import json
import pathlib
import re
import sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import raglab as R

MANUAL_CHANGES = {
    "fu01": ("Abstained", "PEP 517 names pip 19.0 for its initial reference implementation, not the first pip release with in-tree backend support."),
    "fu03": ("Abstained", "No checked-in PEP names the first PyPI project to publish a Literal-annotated API; project names are only examples or references."),
    "fu04": ("Abstained", "PEP 612 defines P.args and P.kwargs but names no mypy release; the mypy 0.930 mention in PEP 655 concerns other types."),
    "fu05": ("Abstained", "PEP 654 explains ExceptionGroup tracebacks but states no default maximum traceback-frame count."),
}


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


manifest = json.loads((ROOT / "eval/fresh_freeze.json").read_text())
questions_path = ROOT / manifest["question_file"]
if hashlib.sha256(questions_path.read_bytes()).hexdigest() != manifest["question_sha256"]:
    raise SystemExit("Frozen questions changed")
corpus = hashlib.sha256()
for path in sorted((ROOT / "data").glob("pep-*.rst")):
    corpus.update(path.name.encode() + b"\0" + path.read_bytes())
if corpus.hexdigest() != manifest["corpus_sha256"]:
    raise SystemExit("PEP corpus changed")

questions = read_jsonl(questions_path)
original = read_jsonl(ROOT / "results/fresh_outputs.jsonl")
original_grades = read_jsonl(ROOT / "results/fresh_grades.jsonl")
ids = [question["id"] for question in questions]
if (len(questions) != manifest["answerable"] + manifest["unanswerable"]
        or ids != [record["id"] for record in original]
        or ids != [record["id"] for record in original_grades]):
    raise SystemExit("Frozen evaluation records do not align")

retriever = R.Retriever(R.load_chunks(), "bm25")
records = []
for question, before, old_grade in zip(questions, original, original_grades):
    hits = retriever.search(question["question"], 5)
    answer = R.answer_extractive(question["question"], hits, retriever)
    evidence = question["evidence"]
    norm = lambda value: " ".join(value.lower().split())
    changed = answer != before["answer"]
    grade, reason = MANUAL_CHANGES[question["id"]] if changed else (old_grade["grade"], old_grade["reason"])
    records.append({
        "id": question["id"], "answer": answer, "original_answer": before["answer"],
        "changed": changed, "grade": grade, "grade_reason": reason,
        "retrieval_hit": bool(evidence and any(
            hit["doc"] == question["doc"] and re.search(evidence, norm(hit["text"]))
            for hit in hits)),
        "regex_match": bool(evidence and re.search(evidence, norm(answer))),
        "abstained": answer == R.ABSTAIN,
        "retrieved_passages": [
            {"rank": rank, "doc": hit["doc"], "section": hit["section"],
             "passage": hit["index_text"]}
            for rank, hit in enumerate(hits, 1)],
    })

changed_ids = [record["id"] for record in records if record["changed"]]
if set(changed_ids) != set(MANUAL_CHANGES):
    raise SystemExit(f"Manual review must cover exactly the changed answers: {changed_ids}")
output_path = ROOT / "results/fresh_regression_outputs.jsonl"
output_path.write_text("".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records))

answerable = manifest["answerable"]
def count(rows, field):
    return sum(bool(row[field]) for row in rows)

before_a, after_a = original[:answerable], records[:answerable]
before_u, after_u = original[answerable:], records[answerable:]
old_labels = Counter(row["grade"] for row in original_grades[:answerable])
new_labels = Counter(row["grade"] for row in after_a)
lines = [
    "# Post-fix regression check", "",
    "These frozen questions informed the extractor fixes. This replay is a **post-fix regression check**, not a new heldout score.", "",
    f"- Frozen questions SHA-256: `{manifest['question_sha256']}` (verified)",
    f"- PEP corpus SHA-256: `{manifest['corpus_sha256']}` (verified)",
    f"- Current extractor SHA-256: `{hashlib.sha256((ROOT / 'raglab.py').read_bytes()).hexdigest()}`",
    "- Path: BM25 top five and the current extractive selector.",
    "- Original answers: [`fresh_outputs.jsonl`](fresh_outputs.jsonl); original grades: [`fresh_grades.jsonl`](fresh_grades.jsonl).",
    "- New answers and all retrieved passages: [`fresh_regression_outputs.jsonl`](fresh_regression_outputs.jsonl).", "",
    "## Before and after", "",
    "| Measure | Frozen original | Post-fix replay |", "|---|---:|---:|",
    f"| Answerable gold-PEP evidence in top five | {count(before_a, 'retrieval_hit')}/20 | {count(after_a, 'retrieval_hit')}/20 |",
    f"| Answerable regex evidence in answer | {count(before_a, 'regex_match')}/20 | {count(after_a, 'regex_match')}/20 |",
    f"| Answerable abstentions | {count(before_a, 'abstained')}/20 | {count(after_a, 'abstained')}/20 |",
    f"| Correct abstentions on unanswerable questions | {count(before_u, 'abstained')}/5 | {count(after_u, 'abstained')}/5 |",
]
for label in ("Complete", "Partial", "Wrong", "Abstained"):
    lines.append(f"| Answerable manually {label} | {old_labels[label]}/20 | {new_labels[label]}/20 |")
lines += ["", "Retrieval hits and regex matches are separate proxies, not manual correctness grades. Unchanged answers retain their original manual grade; changed answers were reviewed against the checked-in PEPs.", "",
          "## Answer comparison", "", "| ID | Changed | Original grade | Post-fix grade |", "|---|---|---|---|"]
for question, before_grade, after in zip(questions, original_grades, records):
    lines.append(f"| {question['id']} | {'Yes' if after['changed'] else 'No'} | {before_grade['grade']} | {after['grade']} |")
lines += ["", f"Changed IDs: **{', '.join(changed_ids)}**. The other {len(records) - len(changed_ids)} answers are unchanged.", "",
          "## Changed answers and manual review", ""]
for record in records:
    if record["changed"]:
        question = questions[ids.index(record["id"])]
        lines += [f"### {record['id']} — {record['grade']}", "", question["question"], "",
                  f"- Before: {record['original_answer']}",
                  f"- After: {record['answer']}",
                  f"- Review: {record['grade_reason']}", ""]
report_path = ROOT / "results/fresh_regression_report.md"
report_path.write_text("\n".join(lines))
print(f"Wrote {len(records)} answers to {output_path.name} and {report_path.name}; changed: {', '.join(changed_ids)}")
