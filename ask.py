"""Usage: python ask.py "What does the walrus operator do?" """
import sys
import raglab as R

q = " ".join(sys.argv[1:]) or sys.exit(__doc__)
ret = R.Retriever(R.load_chunks())
hits = ret.search(q)
print(R.answer_llm(q, hits) if R.llm_available() else R.answer_extractive(q, hits, ret))
print("\nSources:")
for i, h in enumerate(hits, 1):
    print(f"  [{i}] {h['doc']} > {h['section']}")
