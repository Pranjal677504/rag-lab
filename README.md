# RAG Answer Quality Lab

Retrieval-augmented Q&A over 30 Python Enhancement Proposals (PEPs), with a harness that measures retrieval hit-rate, answer quality, faithfulness, and the accuracy of the faithfulness judge itself.

## Run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python ask.py "What decorator makes a protocol class usable with isinstance?"
python evaluate.py          # offline, no API key, writes results/
```

### With an LLM (generation + LLM faithfulness judge)

Any OpenAI-compatible endpoint works.

```bash
# Local, via Ollama
ollama pull llama3.2:3b
export LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=llama3.2:3b

# Or Gemini
export LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
export LLM_MODEL=<model id from AI Studio> LLM_API_KEY=<your key>

python evaluate.py --llm    # writes results/results_llm.md
```

## Results (offline run)

See [results/results.md](results/results.md) and [WRITEUP.md](WRITEUP.md).

| retriever (200-word chunks) | hit@5 | MRR@10 |
|---|---|---|
| BM25 | 0.85 | 0.65 |
| Hybrid (BM25 + LSA, rank fusion) | 0.82 | 0.67 |
| BM25 + plural stripping | 0.93 | 0.68 |

LLM answer and faithfulness numbers are not included yet: run `--llm` to produce them.

## Layout

| path | contents |
|---|---|
| `data/` | 30 PEPs (public domain / CC0), from `python/peps` at commit `627d513` |
| `raglab.py` | chunking, BM25 / TF-IDF / LSA / hybrid retrieval, generators, judges |
| `evaluate.py` | ablation, end-to-end run, judge test |
| `eval/make_questions.py` | 40 answerable + 5 unanswerable questions, writes `questions.jsonl` |
| `eval/judge_cases.py` | 18 labelled claim/context traps for the judge |

## Metrics

- **hit@k**: a top-k chunk comes from the gold PEP and matches the gold evidence regex.
- **doc hit@5**: a top-5 chunk comes from the gold PEP.
- **evidence in answer**: the answer matches the evidence regex. It is a strict proxy and can miss correct paraphrases.
- **faithfulness**: share of answer sentences the LLM judge finds supported by the retrieved context.
- **abstention**: rate of `NOT IN DOCUMENTS` on unanswerable and answerable questions.
