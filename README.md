# RAG Answer Quality Lab

A small, offline-first retrieval-augmented question answering lab built from 30 Python Enhancement Proposals (PEPs). Ask a question, inspect the retrieved sources, and measure where retrieval, answer selection, or faithfulness checks fail. The default path needs no API key or language model.

## Quick start

Run these commands from the repository root. GitHub Actions tests the project with Python 3.12.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

python ask.py "What decorator makes a protocol class usable with isinstance?"
```

The example answers `@runtime_checkable` and lists five retrieved PEP sections beneath it. If the extractor cannot find enough support, it prints `NOT IN DOCUMENTS`. The source list shows where retrieval looked; it does not by itself verify the answer.

## How it works

1. `raglab.py` splits each PEP into sections and overlapping 200-word chunks. The PEP title and section heading are included in the search text.
2. BM25 ranks the chunks and returns the top five. `evaluate.py` also compares TF-IDF, LSA, hybrid ranking, chunk sizes, and simple plural stripping.
3. Without an LLM, the extractor selects a short passage or abstains. With an LLM, the prompt requests answers grounded in numbered passages and citations.
4. The evaluation checks retrieval, answer evidence, abstention, and the faithfulness judge separately.

## Experimental offline evidence coverage

Use `python ask.py --evidence-coverage "What must a build backend do if project metadata lists name in dynamic?"` to run the opt-in selector on the same BM25 top-five passages. The normal `ask.py` command keeps the baseline selector as the default. The experimental path prints its answer and supporting passages; its Python API, `evidence_coverage.select_answer(question, hits)`, also returns each requested part's passage rank, document, section, and exact span offsets. It abstains when a part lacks direct support or supported passages conflict. The first-run Fresh4 comparison below measures this experimental selector on frozen questions.

## Run the offline evaluation

```bash
python evaluate.py                    # 40 answerable + 5 unanswerable development questions
python evaluate.py --dataset heldout  # 8 answerable + 2 unanswerable regression questions
python evaluate.py --dataset fresh2   # score the saved retrieval and manual faithfulness review
python -m unittest discover -s tests -v
```

The development and regression commands regenerate their [development results](results/results.md), [regression results](results/results_heldout.md), and per-question CSV files. The Fresh2 command prints the [retrieval and faithfulness table](results/fresh2_faithfulness.md) from the saved run and reviewed labels. It checks the snapshot and quoted passages before scoring.

### Checked-in offline results

The current figures use the default BM25 retriever and extractive answer selector. “Evidence in answer” means the output matched a reference regex; a regex match is **not** the same as a correct answer.

| Measure | Development | Regression set |
|---|---:|---:|
| Evidence retrieved in top five | 34/40 | 7/8 |
| Original baseline: regex evidence in answer | 16/40 | — |
| Current: regex evidence in answer | 25/40 | 6/8 |
| Abstained on unanswerable questions | 5/5 | 2/2 |
| Abstained on answerable questions | 2/40 | 1/8 |

Separately, the [source-based manual audit](results/q01-q40_audit.md) grades **27/40** development answers Complete. This grade evaluates the answer to the question, while the regex score only checks whether expected text appears.

The regression questions were inspected while improving answer selection. One answerable regression question abstains because its evidence falls outside the top five chunks. The lexical judge gets 10/18 labeled cases right. See [the one-page write-up](WRITEUP.md) for what failed across the development and Fresh2 runs.

The configuration-key question in the regression set illustrates a limitation of the evidence proxy: its regex expects an assignment fragment (`requires = \[`), while the extractive answer correctly gives only the requested key, `requires`. That answer is recorded as a regex miss, reducing the regression evidence score from 7/8 to 6/8 even though the answer itself improved. The question, regex, and scoring rule are unchanged.

### Fresh2 prospective evaluation

In the pinned Fresh2 run at commit `4610b45`, a passage from the gold PEP matched the evidence regex in the top five for **17/20** answerable questions. A manual review found support for **55/56 factual claims (98.2%)** across the 20 returned answers, using only their saved passages. The correctness review graded **5/20** answerable responses Complete, and **3/5** unanswerable questions received correct abstentions. Both replies to unanswerable questions contained supported statements about a nearby topic. See the [faithfulness results](results/fresh2_faithfulness.md) and [correctness review](results/fresh2_frozen_report.md).

The earlier [seen-question regression](results/fresh_regression_v2_report.md) reached **20/20** manually Complete answers and **5/5** correct abstentions after those questions informed extractor changes. The current main extractor changed after the Fresh2 freeze, so Fresh2 measures the pinned extractor, not current main.

### Fresh4 prospective comparison

The [first-run Fresh4 report](results/fresh4_report.md) compares the fixed baseline and `--evidence-coverage` selectors on identical BM25 top-five passages. The gold PEP was retrieved for **20/20** answerable questions. Manual grading found **10/20 Complete** baseline answers versus **0/20 Complete** experimental answers; the baseline abstained on **0/20** answerable questions versus **17/20** for the experimental selector. Correct abstentions on the five unanswerable questions were **2/5** and **5/5**, respectively. The baseline stays the default because it answered substantially more of the answerable questions; `--evidence-coverage` remains experimental.

Among returned answers, **23/23** baseline and **3/3** experimental responses contained literal factual claims supported by their own five passages. These are **answer-level passage-support counts**, not Fresh2's **55/56 individually graded factual claims**. A passage-supported answer can still be off-topic or incomplete; the [saved Fresh4 outputs](results/fresh4_outputs.jsonl) and report record the per-question differences.

### What the metrics mean

- **Hit@k:** at least one of the top `k` chunks comes from the reference PEP and matches its evidence regex.
- **Doc hit@5:** at least one of the top five chunks comes from the reference PEP, whether or not it contains the specific evidence.
- **Evidence in answer:** the answer matches the reference regex. This proxy can miss valid paraphrases and accept irrelevant text with matching words.
- **Abstention:** the answer is exactly `NOT IN DOCUMENTS`. Both missed answerable questions and correctly rejected unanswerable questions are reported.
- **Answer faithfulness:** the share of factual claims supported by the retrieved passages. Fresh2 uses manual claim labels. The optional LLM run reports a separate automated sentence-level estimate.
- **Fresh4 passage support:** the number of returned answers whose stated factual claims are supported by their saved passages, divided by the number of returned answers. Each answer is one unit, regardless of how many claims it contains; this is separate from answer correctness and from Fresh2's claim-level score.

## Optional: use an LLM

Point the project at an endpoint that implements OpenAI-compatible `/chat/completions`. The base URL should stop before that path. The example assumes a compatible server is running locally; replace the model name with one available on your server. Set `LLM_API_KEY` as well if your endpoint requires one.

```bash
export LLM_BASE_URL="http://localhost:11434/v1"
export LLM_MODEL="your-installed-model"
# export LLM_API_KEY="your-api-key"

python ask.py "What decorator makes a protocol class usable with isinstance?"
python evaluate.py --llm
```

When `LLM_BASE_URL` and `LLM_MODEL` are set, `ask.py` switches to LLM answers automatically. `evaluate.py --llm` runs both the extractive and LLM paths and writes `results/results_llm.md` plus a per-question CSV. Add `--dataset heldout` to run the regression set. LLM outputs and citations still need manual review; no LLM results are included in the checked-in reports.

## Repository map

| Path | Purpose |
|---|---|
| `data/` | 30 PEP documents from the [python/peps snapshot](https://github.com/python/peps/commit/627d51359373eac23c1d9af4fa1b486a4242b95d); see each PEP's copyright section for its public-domain or CC0 terms |
| `raglab.py` | Chunking, retrieval, answer selection, LLM calls, and faithfulness judges |
| `ask.py` | Command-line question answering and source listing |
| `evaluate.py` | Retrieval comparisons, answer evaluation, Fresh2 claim scoring, and judge evaluation |
| `eval/` | Question sets and 18 labeled faithfulness judge cases |
| `results/` | Checked-in reports and per-question outputs |
| `tests/` | Offline unit tests run locally and in GitHub Actions |
