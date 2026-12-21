"""Run retrieval, answer and judge evaluations, or score the saved Fresh2 review."""
import argparse, csv, hashlib, json, os, pathlib, random, re
from collections import defaultdict

ap = argparse.ArgumentParser()
ap.add_argument("--llm", action="store_true", help="also generate and judge with the configured LLM")
ap.add_argument("--dataset", choices=("dev", "heldout", "fresh2"), default="dev",
                help="question set to evaluate, or fresh2 to score the saved manual review")
args = ap.parse_args()
root = pathlib.Path(__file__).resolve().parent
if args.dataset == "fresh2":
    if args.llm:
        ap.error("--dataset fresh2 scores saved annotations and cannot be combined with --llm")
    from eval.fresh2_faithfulness import render_report

    try:
        print(render_report(root), end="")
    except ValueError as error:
        raise SystemExit(str(error)) from error
    raise SystemExit(0)

import raglab as R
from eval.judge_cases import CASES

if args.llm and not R.llm_available():
    raise SystemExit("Set LLM_BASE_URL and LLM_MODEL first (see README).")

question_file = root / "eval" / ("heldout.jsonl" if args.dataset == "heldout" else "questions.jsonl")
qs = [json.loads(line) for line in question_file.read_text().splitlines() if line.strip()]
for q in qs:
    if q["doc"] and not re.search(q["evidence"], " ".join(
            (root / "data" / f"{q['doc']}.rst").read_text().lower().split())):
        raise ValueError(f"Gold evidence is missing from {q['doc']}: {q['id']}")
answerable = [q for q in qs if q["doc"]]
norm = lambda s: " ".join(s.split()).lower()
is_hit = lambda q, c: c["doc"] == q["doc"] and bool(re.search(q["evidence"], norm(c["text"])))
out = root / "results"; out.mkdir(exist_ok=True)


def ci(values, n=2000):
    rng = random.Random(0)
    means = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(n))
    return f"{means[int(.025*n)]:.2f}-{means[int(.975*n)]:.2f}"


def table(header, rows):
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] +
                     ["| " + " | ".join(map(str, r)) + " |" for r in rows])


# 1. retrieval ablation
configs = [("bm25", 200, True), ("tfidf", 200, True), ("lsa", 200, True), ("hybrid", 200, True),
           ("bm25", 200, False), ("bm25", 100, True), ("bm25", 400, True),
           ("bm25+stem", 200, True), ("hybrid+stem", 200, True)]
rows = []
for method, size, prefix in configs:
    base, _, stem = method.partition("+")
    ret = R.Retriever(R.load_chunks(size, size // 5, prefix), base, R.stemmed if stem else R.tokens)
    ranks, docranks = [], []
    for q in answerable:
        hits = ret.search(q["question"], 10)
        ranks.append(next((i + 1 for i, c in enumerate(hits) if is_hit(q, c)), 0))
        docranks.append(next((i + 1 for i, c in enumerate(hits) if c["doc"] == q["doc"]), 0))
    at = lambda rs, k: [int(0 < r <= k) for r in rs]
    mean = lambda v: f"{sum(v)/len(v):.2f}"
    rows.append([method, size, "yes" if prefix else "no", mean(at(docranks, 5)), mean(at(ranks, 1)),
                 mean(at(ranks, 3)), mean(at(ranks, 5)), ci(at(ranks, 5)),
                 mean([1 / r if r else 0 for r in ranks])])
retrieval = table(["retriever", "chunk words", "title prefix", "doc hit@5", "hit@1", "hit@3", "hit@5",
                   "95% CI hit@5", "MRR@10"], rows)

# 2. end-to-end answers (default config)
ret = R.Retriever(R.load_chunks())
modes = ["extractive"] + (["llm"] if args.llm else [])
summary, detail = [], []
for mode in modes:
    stats = defaultdict(list)
    for q in qs:
        hits = ret.search(q["question"])
        context = "\n".join(f"[{i}] {h['index_text']}" for i, h in enumerate(hits, 1))
        ans = R.answer_llm(q["question"], hits) if mode == "llm" else R.answer_extractive(q["question"], hits, ret)
        abstained = ans.strip() == R.ABSTAIN
        hit = any(is_hit(q, c) for c in hits) if q["doc"] else None
        correct = bool(re.search(q["evidence"], norm(ans))) if q["doc"] else None
        faith = None
        if not abstained and mode == "llm":
            faith = R.faithfulness(ans, context, R.supported_llm)
            stats["faith"].append(faith)
        if q["doc"]:
            stats["correct"].append(int(correct)); stats["false_abstain"].append(int(abstained))
        else:
            stats["abstain"].append(int(abstained))
        detail.append([mode, q["id"], q["question"], q["doc"], q.get("reference_answer", ""),
                       q.get("support_quote", ""), q.get("evidence", ""), hit, correct, abstained, faith, ans])
    m = lambda k: f"{sum(stats[k])/len(stats[k]):.2f}" if stats[k] else "n/a"
    summary.append([mode, m("correct"), m("faith"), m("false_abstain"), m("abstain")])
answers = table(["generator", "evidence in answer", "faithfulness (LLM judge)", "false abstain",
                 "abstain on unanswerable"], summary)

# 3. judge the judge
judges = {"lexical": R.supported_lexical}
if args.llm:
    judges["llm"] = R.supported_llm
cats = list(dict.fromkeys(c[0] for c in CASES))
jrows = []
for name, judge in judges.items():
    res = defaultdict(list)
    for cat, ctx, claim, gold in CASES:
        ok = int(judge(claim, ctx) == gold); res[cat].append(ok); res["all"].append(ok)
    jrows.append([name] + [f"{sum(res[c])}/{len(res[c])}" for c in cats + ["all"]])
judging = table(["judge"] + cats + ["total"], jrows)

suffix = ("_heldout" if args.dataset == "heldout" else "") + ("_llm" if args.llm else "")
corpus_hash = hashlib.sha256()
for path in sorted((root / "data").glob("pep-*.rst")):
    corpus_hash.update(path.name.encode() + b"\0" + path.read_bytes())
metadata = (f"Dataset: `{args.dataset}` (`{question_file.name}`, SHA-256 `{hashlib.sha256(question_file.read_bytes()).hexdigest()[:12]}`); "
            f"corpus SHA-256 `{corpus_hash.hexdigest()[:12]}`; "
            f"LLM: `{os.environ.get('LLM_MODEL', 'none') if args.llm else 'none'}`.\n\n"
            "Evidence in answer is a regex proxy, not a semantic correctness score.\n\n")
report = (f"# Results\n\n{metadata}## Retrieval ({len(answerable)} answerable questions)\n\n{retrieval}\n\n"
          f"## Answers ({ret.method}, top 5)\n\n{answers}\n\n## Faithfulness judge accuracy\n\n{judging}\n")
(out / f"results{suffix}.md").write_text(report)
with open(out / f"per_question{suffix}.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow("mode id question gold_doc reference_answer support_quote evidence_regex retrieval_hit evidence_in_answer abstained faithfulness answer".split())
    w.writerows(detail)
print(report)
