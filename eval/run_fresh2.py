"""Evaluate Fresh2 with the exact frozen BM25 extractive path.

The freeze check runs before importing the extractor or answering questions.
This writes only a new per-question output file; manual grades are recorded
separately after reviewing the answers against the checked-in PEPs.
"""

import argparse
import hashlib
import json
import pathlib
import re
import sys


ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "eval/fresh2_freeze.json"
OUTPUT = ROOT / "results/fresh2_frozen_outputs.jsonl"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_freeze():
    manifest = json.loads(MANIFEST.read_text())
    questions_path = ROOT / manifest["question_file"]
    actual = {
        "question": sha256(questions_path),
        "extractor": sha256(ROOT / "raglab.py"),
    }
    corpus = hashlib.sha256()
    for path in sorted((ROOT / "data").glob("pep-*.rst")):
        corpus.update(path.name.encode() + b"\0" + path.read_bytes())
    actual["corpus"] = corpus.hexdigest()
    expected = {
        "question": manifest["question_sha256"],
        "extractor": manifest["extractor_sha256"],
        "corpus": manifest["corpus_sha256"],
    }
    for name in ("question", "extractor", "corpus"):
        print(f"{name}: {actual[name]} ({'MATCH' if actual[name] == expected[name] else 'MISMATCH'})")
    if actual != expected:
        raise SystemExit("Freeze hash mismatch; no questions were evaluated")
    return manifest, questions_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true",
                        help="check freeze hashes without importing or running the extractor")
    args = parser.parse_args()
    manifest, questions_path = verify_freeze()
    if args.verify_only:
        return

    questions = [json.loads(line) for line in questions_path.read_text().splitlines() if line.strip()]
    answerable = manifest["answerable"]
    if (len(questions) != answerable + manifest["unanswerable"]
            or len({q["id"] for q in questions}) != len(questions)
            or any(q["doc"] is None for q in questions[:answerable])
            or any(q["doc"] is not None for q in questions[answerable:])):
        raise SystemExit("Frozen question structure does not match the manifest")
    if OUTPUT.exists():
        raise SystemExit(f"Output already exists; refusing to overwrite: {OUTPUT}")

    sys.path.insert(0, str(ROOT))
    import raglab as R

    retriever = R.Retriever(R.load_chunks(), "bm25")
    records = []
    for question in questions:
        hits = retriever.search(question["question"], 5)
        if len(hits) != 5:
            raise SystemExit(f"Expected five passages for {question['id']}; got {len(hits)}")
        answer = R.answer_extractive(question["question"], hits, retriever)
        norm = lambda value: " ".join(value.lower().split())
        evidence = question["evidence"]
        records.append({
            "id": question["id"],
            "question": question["question"],
            "gold_doc": question["doc"],
            "answer": answer,
            "retrieval_hit": bool(evidence and any(
                hit["doc"] == question["doc"] and re.search(evidence, norm(hit["text"]))
                for hit in hits)),
            "regex_match": bool(evidence and re.search(evidence, norm(answer))),
            "abstained": answer == R.ABSTAIN,
            "retrieved_passages": [
                {"rank": rank, "doc": hit["doc"], "section": hit["section"],
                 "passage": hit["index_text"]}
                for rank, hit in enumerate(hits, 1)
            ],
        })

    with OUTPUT.open("x", encoding="utf-8") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"Saved {len(records)} answers and {sum(len(r['retrieved_passages']) for r in records)} "
          f"passages to {OUTPUT}")


if __name__ == "__main__":
    main()
