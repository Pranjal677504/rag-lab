"""Run the frozen fresh questions through the existing offline path."""
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import raglab as R


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


manifest = json.loads((ROOT / "eval/fresh_freeze.json").read_text())
questions_path = ROOT / manifest["question_file"]
if sha256(questions_path) != manifest["question_sha256"]:
    raise SystemExit("Frozen questions changed")
if sha256(ROOT / "raglab.py") != manifest["extractor_sha256"]:
    raise SystemExit("Extractor changed since the questions were frozen")
corpus = hashlib.sha256()
for path in sorted((ROOT / "data").glob("pep-*.rst")):
    corpus.update(path.name.encode() + b"\0" + path.read_bytes())
if corpus.hexdigest() != manifest["corpus_sha256"]:
    raise SystemExit("PEP corpus changed since the questions were frozen")

questions = [json.loads(line) for line in questions_path.read_text().splitlines()]
if len(questions) != manifest["answerable"] + manifest["unanswerable"]:
    raise SystemExit("Frozen question count changed")
retriever = R.Retriever(R.load_chunks(), "bm25")
records = []
for question in questions:
    hits = retriever.search(question["question"], 5)
    answer = R.answer_extractive(question["question"], hits, retriever)
    normalized = lambda value: " ".join(value.lower().split())
    evidence = question["evidence"]
    records.append({
        "id": question["id"],
        "answer": answer,
        "retrieval_hit": bool(evidence and any(
            hit["doc"] == question["doc"] and re.search(evidence, normalized(hit["text"]))
            for hit in hits)),
        "regex_match": bool(evidence and re.search(evidence, normalized(answer))),
        "abstained": answer == R.ABSTAIN,
        "retrieved_passages": [
            {"rank": rank, "doc": hit["doc"], "section": hit["section"],
             "passage": hit["index_text"]}
            for rank, hit in enumerate(hits, 1)],
    })

output = ROOT / "results/fresh_outputs.jsonl"
output.write_text("".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records))
print(f"Saved {len(records)} answers and {sum(len(r['retrieved_passages']) for r in records)} passages to {output}")
