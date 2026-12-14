# RAG Answer Quality Lab

Retrieval-augmented Q&A over 30 Python Enhancement Proposals (PEPs), with a harness that measures retrieval hit-rate, answer quality, faithfulness, and the accuracy of the faithfulness judge itself.

## Run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python ask.py "What decorator makes a protocol class usable with isinstance?"
python evaluate.py                     # development set; offline, no API key
python evaluate.py --dataset heldout   # separate 8-answerable/2-unanswerable set
python -m unittest discover -s tests -v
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

See [development results](results/results.md), [held-out results](results/results_heldout.md), and [WRITEUP.md](WRITEUP.md). The held-out set was written before the first answer-selection change, but its individual failures were inspected during this revision. It is now a regression set, not an untouched estimate of performance.

| retriever (200-word chunks) | dev hit@5 | held-out hit@5 |
|---|---:|---:|
| BM25 (default) | 0.85 | 0.88 |
| Hybrid (BM25 + LSA, rank fusion) | 0.85 | 0.88 |
| BM25 + plural stripping | 0.93 | 0.88 |

The extractive baseline contains the expected evidence in 16/40 development answers and 7/8 held-out answers. It abstains on 5/5 development and 2/2 held-out unanswerable questions. It also abstains on 6/40 development and 1/8 held-out answerable questions. These are regex proxy scores, not semantic answer accuracy. The remaining held-out miss has supporting evidence in the corpus but outside the top five retrieved chunks. LLM answer and faithfulness numbers are not included yet: run `--llm` to produce them.

## Layout

| path | contents |
|---|---|
| `data/` | 30 PEPs (public domain / CC0), from `python/peps` at commit `627d513` |
| `raglab.py` | chunking, BM25 / TF-IDF / LSA / hybrid retrieval, generators, judges |
| `evaluate.py` | development/held-out ablations, end-to-end run, judge test |
| `eval/make_questions.py` | 40 answerable + 5 unanswerable questions, writes `questions.jsonl` |
| `eval/heldout.jsonl` | 8 answerable + 2 unanswerable questions with reference answers |
| `eval/judge_cases.py` | 18 labelled claim/context traps for the judge |
| `tests/` | offline unit tests; also run in GitHub Actions |

## Metrics

- **hit@k**: a top-k chunk comes from the gold PEP and matches the gold evidence regex.
- **doc hit@5**: a top-5 chunk comes from the gold PEP.
- **evidence in answer**: the answer matches the evidence regex. It is a strict proxy and can miss correct paraphrases.
- **faithfulness**: share of answer sentences the LLM judge finds supported by the retrieved context.
- **abstention**: rate of `NOT IN DOCUMENTS` on unanswerable and answerable questions.

The report records short SHA-256 hashes of the dataset and corpus, plus the LLM model ID when used. The `--llm` path asks for numbered passage citations; `ask.py` prints the corresponding source numbers. Citations and LLM judgments still need manual checking.
