"""Replay seen frozen questions without changing the original evaluations."""
import hashlib
import json
import pathlib
import re
import sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import raglab as R

REVIEWS = {
    "f02": ("Complete", "Gives the PEP 20 aphorism about ambiguity.", "pep-0020", 34),
    "f05": ("Complete", "Defines the attribute as the first argument, or None without arguments.", "pep-0380", 119),
    "f11": ("Complete", "Says no: the name remains uninitialized and a module-level read raises NameError.", "pep-0526", 190),
    "f12": ("Complete", "States that a module's public interface must be compatible with the protocol.", "pep-0544", 820),
    "f13": ("Complete", "Names the error raised by generated setters on a frozen instance.", "pep-0557", 441),
    "f14": ("Complete", "Includes both the comma and other-operator precedence relations.", "pep-0572", 344),
    "f19": ("Complete", "States the equal name-set requirement for every OR subpattern.", "pep-0634", 219),
    "f20": ("Complete", "States that the remaining unmatched part propagates on.", "pep-0654", 642),
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def norm(value):
    return " ".join(value.lower().split())


def count(rows, key):
    return sum(bool(row[key]) for row in rows)


def main():
    manifest = json.loads((ROOT / "eval/fresh_freeze.json").read_text())
    questions_path = ROOT / manifest["question_file"]
    if sha256(questions_path) != manifest["question_sha256"]:
        raise SystemExit("Frozen questions changed")
    corpus = hashlib.sha256()
    for path in sorted((ROOT / "data").glob("pep-*.rst")):
        corpus.update(path.name.encode() + b"\0" + path.read_bytes())
    if corpus.hexdigest() != manifest["corpus_sha256"]:
        raise SystemExit("PEP corpus changed")

    first_path = ROOT / "results/fresh_regression_outputs.jsonl"
    questions, first = read_jsonl(questions_path), read_jsonl(first_path)
    ids = [question["id"] for question in questions]
    if (len(questions) != manifest["answerable"] + manifest["unanswerable"]
            or ids != [record["id"] for record in first]
            or any(question["doc"] is None for question in questions[:manifest["answerable"]])
            or any(question["doc"] is not None for question in questions[manifest["answerable"]:])):
        raise SystemExit("Frozen questions and first replay do not align")
    for question in questions:
        if question["id"] in REVIEWS:
            source = ROOT / "data" / f"{question['doc']}.rst"
            if norm(question["support_quote"]) not in norm(source.read_text()):
                raise SystemExit(f"Manual review support quote missing: {question['id']}")

    retriever = R.Retriever(R.load_chunks(), "bm25")
    records = []
    for question, before in zip(questions, first):
        hits = retriever.search(question["question"], 5)
        answer = R.answer_extractive(question["question"], hits, retriever)
        passages = [{"rank": rank, "doc": hit["doc"], "section": hit["section"],
                     "passage": hit["index_text"]} for rank, hit in enumerate(hits, 1)]
        changed = answer != before["answer"]
        grade, reason = REVIEWS[question["id"]][:2] if changed and question["id"] in REVIEWS else (
            before["grade"], before["grade_reason"])
        evidence = question["evidence"]
        records.append({
            "id": question["id"], "answer": answer, "first_replay_answer": before["answer"],
            "changed_from_first_replay": changed, "grade": grade, "grade_reason": reason,
            "retrieval_hit": bool(evidence and any(
                hit["doc"] == question["doc"] and re.search(evidence, norm(hit["text"]))
                for hit in hits)),
            "regex_match": bool(evidence and re.search(evidence, norm(answer))),
            "abstained": answer == R.ABSTAIN,
            "retrieved_passages_changed": passages != before["retrieved_passages"],
            "retrieved_passages": passages,
        })
    changed_ids = [record["id"] for record in records if record["changed_from_first_replay"]]
    if set(changed_ids) != set(REVIEWS):
        raise SystemExit(f"Manual review required for changed answers: {changed_ids}")
    passage_changes = [record["id"] for record in records if record["retrieved_passages_changed"]]

    answerable = manifest["answerable"]
    before_a, after_a = first[:answerable], records[:answerable]
    before_u, after_u = first[answerable:], records[answerable:]
    before_grades = Counter(row["grade"] for row in before_a)
    after_grades = Counter(row["grade"] for row in after_a)
    lines = [
        "# Seen-question regression check (v2)", "",
        "These frozen questions informed the fixes. This is a **seen-question regression check**, "
        "not a new heldout or generalization score.", "",
        f"- Frozen questions SHA-256: `{manifest['question_sha256']}` (verified)",
        f"- PEP corpus SHA-256: `{manifest['corpus_sha256']}` (verified)",
        f"- Current extractor SHA-256: `{sha256(ROOT / 'raglab.py')}`",
        f"- First replay outputs SHA-256: `{sha256(first_path)}`",
        "- Path: BM25 top five and current extractive selector.",
        "- First replay: [`fresh_regression_outputs.jsonl`](fresh_regression_outputs.jsonl).",
        "- V2 answers and passages: [`fresh_regression_v2_outputs.jsonl`](fresh_regression_v2_outputs.jsonl).", "",
        "## First replay versus v2", "",
        "| Measure | First replay | V2 |", "|---|---:|---:|",
        f"| Answerable gold-PEP evidence in top five | {count(before_a, 'retrieval_hit')}/20 | {count(after_a, 'retrieval_hit')}/20 |",
        f"| Answerable regex evidence in answer | {count(before_a, 'regex_match')}/20 | {count(after_a, 'regex_match')}/20 |",
        f"| Answerable abstentions | {count(before_a, 'abstained')}/20 | {count(after_a, 'abstained')}/20 |",
        f"| Correct unanswerable abstentions | {count(before_u, 'abstained')}/5 | {count(after_u, 'abstained')}/5 |",
    ]
    for grade in ("Complete", "Partial", "Wrong", "Abstained"):
        lines.append(f"| Answerable manually {grade} | {before_grades[grade]}/20 | {after_grades[grade]}/20 |")
    lines += ["", "Retrieval hits and regex matches are proxies, separate from manual answer grades. "
              "Unchanged answers carry their first-replay grades; changed answers were checked against the PEPs.", "",
              "## Answer and passage comparison", "",
              "| ID | Answer changed | First grade | V2 grade | Passages changed |", "|---|---|---|---|---|"]
    for before, after in zip(first, records):
        lines.append(f"| {after['id']} | {'Yes' if after['changed_from_first_replay'] else 'No'} | "
                     f"{before['grade']} | {after['grade']} | "
                     f"{'Yes' if after['retrieved_passages_changed'] else 'No'} |")
    lines += ["", f"Changed answers: **{', '.join(changed_ids)}**. "
              f"The other {len(records) - len(changed_ids)} answers are unchanged.",
              f"Changed retrieved-passage lists: **{', '.join(passage_changes) if passage_changes else 'none'}** "
              f"({len(passage_changes)}/{len(records)}).", "",
              "## Changed answers and source review", ""]
    for question, before, after in zip(questions, first, records):
        if not after["changed_from_first_replay"]:
            continue
        _, reason, doc, line = REVIEWS[question["id"]]
        lines += [f"### {question['id']} — {after['grade']}", "", question["question"], "",
                  f"- First replay: {before['answer']}", f"- V2: {after['answer']}",
                  f"- Review: {reason} [Source](../data/{doc}.rst#L{line}).", ""]

    output_path = ROOT / "results/fresh_regression_v2_outputs.jsonl"
    report_path = ROOT / "results/fresh_regression_v2_report.md"
    output_path.write_text("".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records))
    report_path.write_text("\n".join(lines).rstrip("\n") + "\n")
    print(f"Wrote {len(records)} answers; changed: {', '.join(changed_ids)}; "
          f"retrieved-passage changes: {len(passage_changes)}")


if __name__ == "__main__":
    main()
