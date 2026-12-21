"""Usage: python ask.py [--evidence-coverage] "What does the walrus operator do?" """
import sys
import raglab as R

coverage = len(sys.argv) > 1 and sys.argv[1] == "--evidence-coverage"
q = " ".join(sys.argv[2:] if coverage else sys.argv[1:]) or sys.exit(__doc__)
ret = R.Retriever(R.load_chunks())
hits = ret.search(q)
if coverage:
    from evidence_coverage import select_answer
    result = select_answer(q, hits)
    print(result.answer)
    if result.evidence:
        print("\nEvidence:")
        for link in result.evidence:
            print(f"  [{link.rank}] {link.doc} > {link.section}: {link.span}")
else:
    print(R.answer_llm(q, hits) if R.llm_available() else R.answer_extractive(q, hits, ret))
print("\nSources:")
for i, h in enumerate(hits, 1):
    print(f"  [{i}] {h['doc']} > {h['section']}")
