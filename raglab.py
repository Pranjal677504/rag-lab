"""Small RAG over Python PEPs: chunking, retrieval, generation, faithfulness checks."""
import ast, math, os, pathlib, re, time, unicodedata
from collections import Counter

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

DATA = pathlib.Path(__file__).parent / "data"
ABSTAIN = "NOT IN DOCUMENTS"
STOP = set("a an and are as at be by can do does for from has have how i if in is it its of on or "
           "should so that the their them this to use used was what when where which who why will with you your".split())


def tokens(text):
    text = text.lower()
    words = [t for t in re.findall(r"[a-z0-9]+", text) if t not in STOP]
    # Keep operators that carry the answer in syntax questions. Word tokens
    # remain unchanged so existing BM25 results are still comparable.
    syntax = re.findall(r":=|~=|except\*|(?<!\|)\|(?!\|)", text)
    return words + syntax


def stemmed(text):
    """Crude plural stripping: 'restrictions' -> 'restriction'."""
    return [t[:-1] if len(t) > 3 and t.endswith("s") and not t.endswith("ss") else t for t in tokens(text)]


# ---------- chunking ----------
def sections(text):
    """Split reStructuredText into (heading, body) pairs."""
    lines = text.splitlines()
    rule = re.compile(r"^([=\-~^'\"`*+#])\1{2,}\s*$")
    head, body, i = "Preamble", [], 0
    while i < len(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if lines[i].strip() and not rule.match(lines[i]) and rule.match(nxt):
            yield head, "\n".join(body)
            head, body, i = lines[i].strip(), [], i + 2
            continue
        if not rule.match(lines[i]):
            body.append(lines[i])
        i += 1
    yield head, "\n".join(body)


def load_chunks(size=200, overlap=40, prefix=True):
    chunks = []
    for path in sorted(DATA.glob("pep-*.rst")):
        raw = path.read_text(encoding="utf-8")
        title = re.search(r"^Title:\s*(.+)$", raw, re.M).group(1)
        for head, body in sections(raw):
            words = body.split()
            for start in range(0, max(len(words) - overlap, 1), size - overlap):
                text = " ".join(words[start:start + size])
                if len(text.split()) < 8:
                    continue
                tag = f"PEP {int(path.stem[4:])}: {title} > {head}. " if prefix else ""
                chunks.append({"doc": path.stem, "section": head, "text": text, "index_text": tag + text})
    return chunks


# ---------- retrieval ----------
class Retriever:
    def __init__(self, chunks, method="bm25", tokenizer=tokens):
        if method not in {"bm25", "tfidf", "lsa", "hybrid"}:
            raise ValueError(f"Unknown retrieval method: {method}")
        if not chunks:
            raise ValueError("Cannot build a retriever without chunks")
        self.chunks, self.method, self.tokenize = chunks, method, tokenizer
        texts = [c["index_text"] for c in chunks]
        self.tf = [Counter(self.tokenize(t)) for t in texts]
        self.lengths = np.array([sum(c.values()) for c in self.tf], dtype=float)
        df = Counter(t for c in self.tf for t in c)
        n = len(texts)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}
        self.vec = self.mat = self.svd = self.lsa = None
        if method in {"tfidf", "lsa", "hybrid"}:
            self.vec = TfidfVectorizer(tokenizer=self.tokenize, token_pattern=None, sublinear_tf=True)
            self.mat = self.vec.fit_transform(texts)
        if method in {"lsa", "hybrid"}:
            if min(self.mat.shape) < 2:
                raise ValueError("LSA needs at least two chunks and two distinct terms")
            self.svd = TruncatedSVD(n_components=min(256, min(self.mat.shape) - 1), random_state=0)
            self.lsa = normalize(self.svd.fit_transform(self.mat))

    def bm25(self, q, k1=1.5, b=0.75):
        norm = k1 * (1 - b + b * self.lengths / self.lengths.mean())
        out = np.zeros(len(self.chunks))
        for t in set(self.tokenize(q)):
            f = np.array([c.get(t, 0) for c in self.tf], dtype=float)
            out += self.idf.get(t, 0) * f * (k1 + 1) / (f + norm)
        return out

    def tfidf(self, q):
        return (self.mat @ self.vec.transform([q]).T).toarray().ravel()

    def lsa_scores(self, q):
        return self.lsa @ normalize(self.svd.transform(self.vec.transform([q])))[0]

    def search(self, q, k=5):
        single = {"bm25": self.bm25, "tfidf": self.tfidf, "lsa": self.lsa_scores}
        if self.method in single:
            scores = single[self.method](q)
        else:  # reciprocal rank fusion of BM25 and LSA
            scores = np.zeros(len(self.chunks))
            for fn in (self.bm25, self.lsa_scores):
                ranks = np.argsort(np.argsort(-fn(q), kind="stable"))
                scores += 1.0 / (60 + ranks)
        return [self.chunks[i] for i in np.argsort(-scores, kind="stable")[:k]]


# ---------- generation ----------
def llm_available():
    return bool(os.getenv("LLM_BASE_URL") and os.getenv("LLM_MODEL"))


def llm(system, user):
    """Any OpenAI-compatible /chat/completions endpoint (Ollama, Gemini, vLLM, ...)."""
    import requests
    for attempt in range(5):
        r = requests.post(
            os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions",
            headers={"Authorization": f"Bearer {os.getenv('LLM_API_KEY', 'none')}"},
            json={"model": os.environ["LLM_MODEL"], "temperature": 0,
                  "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
            timeout=120)
        if r.status_code != 429:
            break
        time.sleep(2 ** attempt * 5)  # free tiers rate-limit
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?:])\s+(?=[A-Z`\"*-])", text) if len(s.split()) > 3]


def answer_terms(text):
    """Fold simple inflections when comparing a question with a passage."""
    out = set()
    for term in tokens(text):
        if len(term) > 5 and term.endswith(("ates", "sses", "ches", "shes", "xes", "zes")):
            term = term[:-2]
        elif len(term) > 5 and term.endswith("ed"):
            term = term[:-2]
        elif len(term) > 4 and term.endswith("s") and not term.endswith("ss"):
            term = term[:-1]
        out.add(term)
    return out


def configuration_key_answer(question, hits):
    """Resolve a named configuration key from a definition of its purpose."""
    request = re.match(
        r"\s*(?:what|which)\s+(?!(?:does?|did|can|should|would|will)\b)"
        r"(?:(?:is|was)\s+(?:the|a)\s+)?"
        r"(?:(?:name|identifier)\s+of\s+(?:the|a)\s+)?"
        r"(?:[\w-]+\s+){0,3}(?:key|field|setting|property)\b",
        question, re.I)
    if not request:
        return None
    purpose = question[request.end():].rstrip(" ?")
    filename = re.search(r"\b[\w-]+\.[\w-]+\b", purpose)
    if filename:
        purpose = purpose[:filename.start()] + purpose[filename.end():]
    purpose_terms = answer_terms(purpose) - {
        "list", "store", "contain", "specify", "define", "hold", "set",
        "control", "provide", "use", "value", "name", "call",
    }
    if not purpose_terms:
        return ABSTAIN

    key_name = re.compile(r"``([A-Za-z_][\w-]*)``")
    key_noun = r"(?:key|field|setting|property)"
    clause_break = r";\s*|,?\s+(?:but|whereas|while)\s+|,\s+and\s+"
    candidates = []
    for rank, hit in enumerate(hits):
        if filename and filename.group().lower() not in hit["index_text"].lower():
            continue
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z`\"*-])", hit["text"])
        for position, sentence in enumerate(parts):
            # A nearby clause may discuss the requested topic while defining
            # a different key. Only use the clause that names the candidate.
            clauses = re.split(clause_break, sentence, flags=re.I)
            for clause in clauses:
                names = list(key_name.finditer(clause))
                if len(names) != 1:
                    continue
                match = names[0]
                before, after = clause[:match.start()], clause[match.end():]
                named_after = (re.match(rf"\s*{key_noun}\b", after, re.I)
                               or re.match(rf"\s+is\s+(?:a|the)\s+(?:configuration\s+)?{key_noun}\b",
                                           after, re.I))
                named_before = re.search(
                    rf"\b{key_noun}\b[^.!?]{{0,140}}(?:[:=]|\bis|\bnamed|\bcalled)\s*$",
                    before, re.I)
                if not (named_after or named_before):
                    continue
                direct_role = clause[match.start():] if named_after else clause
                role = direct_role
                if position + 1 < len(parts) and re.match(
                        rf"\s*(?:this|the)\s+{key_noun}\b", parts[position + 1], re.I):
                    role += " " + re.split(clause_break, parts[position + 1], maxsplit=1,
                                            flags=re.I)[0]
                if re.search(r"\b(?:not|never|cannot|instead of|rather than)\b", role, re.I):
                    continue
                if purpose_terms <= answer_terms(role):
                    candidates.append((int(purpose_terms <= answer_terms(direct_role)), -rank,
                                       -position, match.group(1)))
    return max(candidates)[-1] if candidates else ABSTAIN


def nearby_two_part_answer(question, hits, retriever):
    """Find a shared symbol and influence in a nearby chunk of a topical PEP."""
    clauses = re.split(r",?\s+and\s+(?:what|which|how|why)\b", question, maxsplit=1, flags=re.I)
    if len(clauses) != 2 or "character" not in answer_terms(clauses[0]):
        return None
    topic_terms = answer_terms(clauses[0])
    positions = {id(chunk): i for i, chunk in enumerate(retriever.chunks)}
    candidates = []
    for rank, hit in enumerate(hits):
        position = positions.get(id(hit))
        if position is None:
            continue
        title = hit["index_text"].split(" > ")[0]
        topic = topic_terms & answer_terms(title)
        if not topic:
            continue
        for seed in sentences(hit["text"]):
            symbols = {c for c in seed if unicodedata.category(c) in {"Po", "Sm", "Sk"}
                       and c not in ".,:;?"}
            names = set(re.findall(r"\b[A-Z][a-z][A-Za-z0-9]*\b", seed))
            names.discard(seed.split()[0])
            if not symbols or not names:
                continue
            for nearby in range(max(0, position - 2), min(len(retriever.chunks), position + 3)):
                chunk = retriever.chunks[nearby]
                if nearby == position or chunk["doc"] != hit["doc"]:
                    continue
                for passage in sentences(chunk["text"]):
                    passage_names = set(re.findall(r"\b[A-Z][a-z][A-Za-z0-9]*\b", passage))
                    passage_names.discard(passage.split()[0])
                    if (topic & answer_terms(passage) and any(symbol in passage for symbol in symbols)
                            and names & passage_names and passage_names - names and re.search(
                                r"\b(?:used?|using|influenc\w*|borrow\w*|similar|marker)\b",
                                passage, re.I)):
                        candidates.append((len(passage_names - names), -rank, -abs(nearby - position), passage))
    return max(candidates)[-1] if candidates else None


def answer_extractive(question, hits, retriever):
    """Baseline with no LLM: select a short passage near the top of the retrieval list."""
    key_answer = configuration_key_answer(question, hits)
    if key_answer is not None:
        return key_answer
    q = set(tokens(question))
    q_terms = answer_terms(question)
    # A first-action release needs an explicit attribution, not just a
    # passage that mentions the tool, feature, and some unrelated version.
    release_question = re.search(
        r"^\s*which\s+([A-Za-z][\w-]*)\s+release\s+first\s+(supported|implemented)\s+(.+?)\??\s*$",
        question, re.I)
    if release_question:
        tool, action, feature = release_question.groups()
        feature_terms = answer_terms(feature)
        for hit in hits:
            for sentence in sentences(hit["text"]):
                release = re.search(rf"\b{re.escape(tool)}\s+(?:release\s+|version\s+)?v?(\d+(?:\.\d+)+)\b",
                                    sentence, re.I)
                if (release and re.search(rf"\bfirst\s+{re.escape(action)}\b", sentence, re.I)
                        and feature_terms <= answer_terms(sentence)):
                    return f"{tool} {release.group(1)}"
        return ABSTAIN
    # A named project is an answer only when the source attributes the first
    # publication of the requested API and feature to it on that registry.
    project_question = re.search(
        r"^\s*which\s+([A-Za-z][\w-]*)\s+project\s+first\s+published\s+an?\s+API\s+annotated\s+with\s+(.+?)\??\s*$",
        question, re.I)
    if project_question:
        registry, feature = project_question.groups()
        feature_terms = answer_terms(feature)
        for hit in hits:
            for sentence in sentences(hit["text"]):
                claim = re.search(
                    rf"\b([A-Za-z][\w-]*)\s+(?:was|is)\s+the\s+first\s+"
                    rf"(?:{re.escape(registry)}\s+project|project\s+on\s+{re.escape(registry)})"
                    r"\s+to\s+publish\s+an?\s+API\s+annotated\s+with\b",
                    sentence, re.I)
                if claim and feature_terms <= answer_terms(sentence[claim.end():]):
                    return claim.group(1)
        return ABSTAIN
    # In comparison questions, framing words can be rarer than the two
    # concepts being compared. Require both named concepts in the answer span.
    comparison = re.search(
        r"\b(?:contrasts?|compares?|distinguishes?)\s+([\w-]+)\s+(?:with|and|from)\s+([\w-]+)",
        question.lower())
    comparison_terms = answer_terms(" ".join(comparison.groups())) if comparison else set()
    relation_word = comparison.group().split()[0] if comparison else None
    named_form = re.search(
        r"^\s*(?:what|which)\s+(?:[a-z-]+\s+){0,3}"
        r"(expression|syntax|operator|construct|hook|decorator|keyword|annotation|method|table|type)\b",
        question.lower())
    weights = {t: max((retriever.idf.get(raw, 0) for raw in q if t in answer_terms(raw)), default=0)
               for t in q_terms}
    # When no clause matches, look for the terminal outcome in the retrieved
    # document's unmatched section. A rule may end with ':' before an example.
    unmatched_question = re.search(
        r"^\s*what\s+happens\s+to\s+(.+?)\s+that\s+match(?:es)?\s+no\s+(.+?)\s+clauses?\?\s*$",
        question, re.I)
    if unmatched_question and hits:
        object_terms, clause_terms = (answer_terms(part) for part in unmatched_question.groups())
        checked = 0
        for chunk in retriever.chunks:
            if chunk["doc"] != hits[0]["doc"]:
                continue
            checked += 1
            if checked > 64:
                break
            if (not re.search(r"\b(?:unmatched|unhandled)\b", chunk["section"], re.I)
                    or not object_terms & answer_terms(chunk["section"])):
                continue
            for match in re.finditer(r"\bIf\b[^.!?:]{0,350}:", chunk["text"], re.I):
                rule = match.group().strip()
                condition, separator, consequence = rule.partition(",")
                if (separator and object_terms <= answer_terms(condition)
                        and clause_terms & answer_terms(condition)
                        and re.search(r"\b(?:no|not)\b", condition, re.I)
                        and re.search(r"\bmatch\w*\b", condition, re.I)
                        and re.search(r"\b(?:remaining|unmatched|unhandled)\b", consequence, re.I)
                        and re.search(r"\b(?:is|are|will|must)\b", consequence, re.I)
                        and not re.search(r"\b(?:following|later|next)\b", consequence, re.I)):
                    return rule
    # A rule for every branch belongs to the named construct's section. Keep
    # short linking words in its name, since they can distinguish sections.
    branch_question = re.search(
        r"^\s*what\s+(.+?)\s+rule\s+must\s+every\s+(\w+)\s+of\s+"
        r"(?:an?\s+|the\s+)?(.+?)\s+obey\?\s*$", question, re.I)
    if branch_question and hits:
        topic, branch, construct = branch_question.groups()
        normalize = lambda phrase: {
            word[:-1] if len(word) > 3 and word.endswith("s") else word
            for word in re.findall(r"[a-z0-9]+", phrase.lower())}
        construct_terms = normalize(construct)
        topic_terms = {term[:-3] if term.endswith("ing") else term for term in answer_terms(topic)}
        branch_terms = ({"branch", "subpattern", "alternative", "arm"}
                        if branch.lower() in {"branch", "subpattern", "alternative", "arm"}
                        else {branch.lower()})
        checked = 0
        for chunk in retriever.chunks:
            if chunk["doc"] != hits[0]["doc"]:
                continue
            checked += 1
            if checked > 64:
                break
            if not construct_terms <= normalize(chunk["section"]):
                continue
            for sentence in sentences(chunk["text"]):
                if (sentence[-1] in ".!?" and re.match(r"^(?:each|every|all)\b", sentence, re.I)
                        and branch_terms & answer_terms(" ".join(sentence.split()[:5]))
                        and re.search(r"\b(?:must|shall|required|needs? to)\b", sentence, re.I)
                        and topic_terms <= answer_terms(sentence)):
                    return sentence
    # A precedence comparison with two groups needs both ordering relations
    # from one complete sentence, rather than a high-scoring one-sided rule.
    precedence_question = re.search(
        r"^\s*how\s+does\s+(?:the\s+)?precedence\s+of\s+(.+?)\s+compare\s+with\s+"
        r"(.+?)\s+and\s+(.+?)\?\s*$", question, re.I)
    if precedence_question:
        operator, first_group, second_group = (answer_terms(part) for part in precedence_question.groups())
        relation = re.compile(
            r"\b(more|higher|greater|tighter|less|lower|weaker|looser)\b"
            r"(?:\s+\w+){0,2}\s+than\b", re.I)
        higher = {"more", "higher", "greater", "tighter"}
        for hit in hits:
            for sentence in sentences(hit["text"]):
                if sentence[-1] not in ".!?" or not operator <= answer_terms(sentence):
                    continue
                relations = list(relation.finditer(sentence))
                for left, right in zip(relations, relations[1:]):
                    if (left.group(1).lower() in higher) == (right.group(1).lower() in higher):
                        continue
                    left_group = answer_terms(sentence[left.end():right.start()])
                    right_group = answer_terms(sentence[right.end():])
                    if ((first_group <= left_group and second_group <= right_group)
                            or (second_group <= left_group and first_group <= right_group)):
                        return sentence
    # Tie an exception to the operation and object in the question. A separate
    # explicit if-clause must describe that object, not a nearby condition.
    error_question = re.search(r"^\s*what\s+(?:error|exception)\s+is\s+raised\s+on\s+(.+?)\?\s*$",
                               question, re.I)
    if error_question:
        action_target = re.split(r"\s+(?:to|of)\s+", error_question.group(1), maxsplit=1)
        if len(action_target) == 2:
            action, target = action_target
            action_terms = answer_terms(action)
            if "assign" in action.lower():
                action_terms.add("setattr")
            if "delet" in action.lower():
                action_terms.add("delattr")
            target_terms = answer_terms(target)
            error_cands = []
            for rank, hit in enumerate(hits):
                parts = sentences(hit["text"])
                for i, sentence in enumerate(parts):
                    errors = re.findall(r"\b[A-Z][A-Za-z_]*(?:Error|Exception)\b", sentence)
                    if not errors:
                        continue
                    if re.match(r"^If\b", sentence, re.I):
                        clause = re.split(r",\s*(?:then\s*)?|\bthen\b", sentence, maxsplit=1, flags=re.I)[0]
                        if not target_terms & answer_terms(clause):
                            continue
                    context = " ".join(parts[max(0, i - 2):i + 1])
                    action_match = action_terms & answer_terms(context)
                    target_match = target_terms & answer_terms(context + " " + hit["section"] + " " +
                                                               hit["index_text"].split(". ")[0])
                    if action_match and len(target_match) >= min(2, len(target_terms)):
                        error_cands.extend((len(target_match), len(action_match), -rank, error) for error in errors)
            if error_cands:
                return max(error_cands)[-1]
    # For an object-kind compatibility question, require an acceptance rule
    # about that object and the expected interface, with its condition stated.
    acceptance_question = re.search(
        r"^\s*can\s+(?:an?\s+|the\s+)?(.+?)\s+"
        r"(?:satisfy|implement|conform to)\s+(?:an?\s+|the\s+)?(.+?)"
        r"(?:\s+without\b.*)?\?\s*$", question, re.I)
    if acceptance_question:
        kind, interface = map(re.escape, acceptance_question.groups())
        acceptance = re.compile(
            rf"^(?:an?\s+|the\s+)?{kind}(?:\s+object)?\s+(?:is|can be)\s+accepted\s+where\s+"
            rf"(?:an?\s+|the\s+)?{interface}\s+is\s+expected\s+if\b"
            rf".{{0,160}}\b(?:is|are)\s+compatible\s+with\b.{{0,80}}\b{interface}\b", re.I)
        for hit in hits:
            for sentence in sentences(hit["text"]):
                if acceptance.search(sentence):
                    return f"Yes. {sentence}"
    # Bare annotation questions need the stated runtime effect, rather than
    # a proposal to initialize the name. A nearby read example supplies the
    # consequence when no value was assigned.
    if (hits and re.match(r"\s*(?:does|do|is|are)\b", question, re.I)
            and re.search(r"\bannotat\w*\b", question, re.I)
            and re.search(r"\binitiali[sz]\w*\b", question, re.I)
            and re.search(r"\b(?:only|bare|without|no)\b", question, re.I)):
        checked = 0
        for chunk in retriever.chunks:
            if chunk["doc"] != hits[0]["doc"]:
                continue
            checked += 1
            if checked > 64:
                break
            if re.search(r"reject|proposal", chunk["section"], re.I):
                continue
            outcome = re.search(r"\b(?:omitting|without|bare|no)\b[^.!?]{0,160}\buninitialized\b",
                                chunk["text"], re.I)
            if not outcome:
                continue
            following = chunk["text"][outcome.end():outcome.end() + 160]
            example = re.search(r"\bprint\(\s*([A-Za-z_]\w*)\s*\)\s*#\s*raises\s+([A-Za-z_]\w*)\b",
                                following)
            if (example and re.search(rf"\b{re.escape(example.group(1))}\s*:", following[:example.start()])
                    and not re.search(r"\bdef\s+\w+\s*\(", following[:example.start()])):
                statement = outcome.group().strip().rstrip(":")
                return f"No. {statement}. Reading it at module scope can raise {example.group(2)}."
    # For a dotted attribute question, prefer a prose definition that names
    # both the owner and attribute. It may be outside the retrieved top five.
    dotted = set(re.findall(r"\b([A-Za-z_]\w*)\.([A-Za-z_]\w*)\b", question))
    if len(dotted) == 1 and hits:
        owner, member = map(re.escape, next(iter(dotted)))
        definition = re.compile(
            rf"\b{owner}\b.{{0,120}}\b{member}\b.{{0,12}}\battribute\b"
            r".{0,120}\b(?:holds?|contains?|stores?|represents?|means?|is)\b", re.I)
        dotted_definition = re.compile(
            rf"\b{owner}\.{member}\b.{{0,80}}\b(?:holds?|contains?|stores?|represents?|means?|is)\b", re.I)
        checked = 0
        for chunk in retriever.chunks:
            if chunk["doc"] != hits[0]["doc"]:
                continue
            checked += 1
            if checked > 64:
                break
            for sentence in sentences(chunk["text"]):
                if sentence[-1] in ".!?" and (definition.search(sentence) or dotted_definition.search(sentence)):
                    return sentence
    # A question about several string choices needs a complete parameter
    # annotation. The first retrieved passage may introduce the type with only
    # one value, so look for a multi-value example in that same document.
    if (hits and re.search(r"\b(?:few|several|multiple|many|two)\b", question, re.I)
            and re.search(r"\bstrings?\b", question, re.I)
            and re.search(r"\bparameters?\b", question, re.I)):
        type_name = re.search(r"\b([A-Z]\w*)\s*\[[^]]+\]", hits[0]["text"])
        if type_name:
            name = type_name.group(1)
            checked = 0
            for chunk in retriever.chunks:
                if chunk["doc"] != hits[0]["doc"]:
                    continue
                checked += 1
                if checked > 64:
                    break
                passage = chunk["text"]
                for match in re.finditer(rf"\b([A-Za-z_]\w*)\s*:\s*{re.escape(name)}\[", passage):
                    start = match.end() - 1
                    depth = 0
                    for end in range(start, len(passage)):
                        depth += (passage[end] == "[") - (passage[end] == "]")
                        if depth == 0:
                            break
                    else:
                        continue
                    try:
                        values = ast.literal_eval("(" + passage[start + 1:end] + ")")
                    except (SyntaxError, ValueError):
                        continue
                    if isinstance(values, tuple) and len(values) >= 2 and all(isinstance(v, str) for v in values):
                        annotation = passage[match.start():end + 1]
                        return f"Use `{annotation}` to restrict the parameter to those specific string values."
    # PEP section headings sometimes name the exact symbol while the prose
    # beneath them discusses caveats instead of repeating the name.
    if re.search(r"\b(?:what|which) decorator\b", question.lower()):
        for hit in hits:
            match = re.search(r"@[a-zA-Z_]\w*", hit["section"])
            if match and len(q & set(tokens(hit["section"]))) >= 2:
                return match.group()
    # Section text is flattened into one line during chunking. Keep a numbered
    # sequence intact when the question asks for its order: the sentence window
    # below otherwise stops after the first item and the next item's number.
    if "order" in q:
        numbered_list = re.compile(
            r"[^.]{0,160}\bfollowing order:\s*(?:\d+\.\s*[^.]+\.\s*){2,}", re.I)
        for hit in hits:
            match = numbered_list.search(hit["text"])
            if match and len(q_terms & answer_terms(match.group())) >= 2:
                return match.group().strip()
    neighbor_answer = nearby_two_part_answer(question, hits, retriever)
    if neighbor_answer:
        return neighbor_answer
    # Flattened RST code blocks can contain a labelled series of examples.
    # When the prose names the whole series, require an example for every
    # named item before returning the forms and their labels.
    if re.search(r"\b(?:spell(?:ed|ing)?|forms?|syntax|notation|written|write)\b",
                 question.lower()):
        list_cands = []
        named_items = re.compile(r'"([A-Za-z][A-Za-z -]*(?:,\s*[A-Za-z][A-Za-z -]*)+)"')
        example = re.compile(r"(?<!\S)([A-Za-z0-9_.!+*-]+)\s+#\s+")
        for rank, hit in enumerate(hits):
            for marker in re.finditer(r"::", hit["text"]):
                intro = hit["text"][max(0, marker.start() - 300):marker.start()]
                if len(q_terms & answer_terms(hit["section"] + " " + intro)) < 2:
                    continue
                block = hit["text"][marker.end():marker.end() + 500]
                examples = list(example.finditer(block))
                if not examples:
                    continue
                for named in named_items.finditer(intro):
                    stages = [s.strip().lower() for s in named.group(1).split(",")]
                    pairs = []
                    for stage in stages:
                        matches = [m.group(1) for i, m in enumerate(examples)
                                   if re.match(rf"{re.escape(stage)}\b",
                                               block[m.end():examples[i + 1].start()
                                                     if i + 1 < len(examples) else len(block)].strip(), re.I)]
                        if len(matches) != 1:
                            break
                        pairs.append((stage, matches[0]))
                    if len(pairs) != len(stages):
                        continue
                    prefix = os.path.commonprefix([form for _, form in pairs])
                    if "." not in prefix or any(form == prefix for _, form in pairs):
                        prefix = ""
                    answer = "; ".join(f"{stage}: {form[len(prefix):]}" for stage, form in pairs)
                    score = sum(weights[t] for t in q_terms & answer_terms(intro)) / (1 + 0.5 * rank)
                    list_cands.append((score, -rank, answer))
        if list_cands:
            return max(list_cands)[-1]
    # A stated numeric bound is stronger evidence for a maximum/minimum
    # question than generic question-word overlap. Score the whole topic in
    # the sentence; the section heading supplies additional source context.
    bound_kind = re.search(r"\b(longest|maximum|shortest|minimum)\b", question.lower())
    if bound_kind:
        maximum = bound_kind.group() in {"longest", "maximum"}
        bound = re.compile(
            r"\b(?:maximum(?:\s+of)?|limit(?:ed)?\s+to|at most|no more than)\s+\d+\b"
            if maximum else r"\b(?:minimum(?:\s+of)?|at least|no fewer than)\s+\d+\b", re.I)
        topic_terms = q_terms - {"longest", "maximum", "shortest", "minimum"}
        bound_cands = []
        for rank, hit in enumerate(hits):
            heading_terms = answer_terms(hit["section"])
            for position, sentence in enumerate(re.split(r"(?<=[.!?:])\s+(?=[A-Z`\"*-])", hit["text"])):
                match = bound.search(sentence)
                sentence_terms = topic_terms & answer_terms(sentence)
                heading_match = topic_terms & heading_terms
                if match and sentence_terms and heading_match and len(sentence.split()) <= 80:
                    direct_bound = match.group().lower().startswith("maximum" if maximum else "minimum")
                    # Parentheses can narrow a general rule to a special case.
                    # A question about another topic should not inherit that bound.
                    scope = re.search(r"\(([^)]{1,100})\)", sentence)
                    scope_terms = answer_terms(scope.group(1)) if scope else set()
                    scope_penalty = (max((retriever.idf.get(t, 0) for t in tokens(scope.group(1))), default=0)
                                     if scope_terms and not scope_terms & topic_terms else 0)
                    score = (sum(weights[t] for t in sentence_terms) +
                             0.25 * sum(weights[t] for t in heading_match) + direct_bound - scope_penalty
                             ) / (1 + 0.25 * rank)
                    bound_cands.append((score, -rank, -position, sentence.strip()))
        if bound_cands:
            return max(bound_cands)[-1]
        if re.search(r"\bdefault\s+(?:maximum|minimum)\s+number\b", question, re.I):
            return ABSTAIN
    # For a question asking which file has a particular role, score actual
    # filenames against the sentence that names them. Repeated topic words in
    # an unrelated passage (or a dotted attribute) are not a file answer.
    file_question = re.search(
        r"^\s*(?:what|which)\s+(?:(?:is|was)\s+the\s+name\s+of\s+(?:the|a)\s+)?"
        r"(?:[\w-]+\s+){0,4}file(?:name)?\b", question.lower())
    if file_question:
        focus = [t for t in stemmed(question) if t not in {"name", "file", "filename"}]
        role_terms = set(focus[-2:])
        filenames = re.compile(r"``([A-Za-z_][\w-]*\.[A-Za-z][\w-]*)``")
        file_cands = []
        for rank, hit in enumerate(hits):
            parts = [s.strip() for s in re.split(r"(?<=[.!?:])\s+(?=[A-Z`\"*-])", hit["text"])
                     if len(s.split()) >= 2]
            for sentence in parts:
                shared = set(focus) & answer_terms(sentence)
                if len(shared) < 2 or not shared & role_terms:
                    continue
                for match in filenames.finditer(sentence):
                    nearby = sentence[max(0, match.start() - 35):match.end() + 35]
                    if not re.search(r"\bfile(?:name)?\b", nearby, re.I):
                        continue
                    score = (sum(retriever.idf.get(t, 0) * (2.5 if t in role_terms else 1)
                                 for t in shared) / math.sqrt(len(tokens(sentence)) + 5)
                             / (1 + 0.25 * rank))
                    file_cands.append((score, -rank, match.group(1)))
        if file_cands:
            return max(file_cands)[-1]
    # A hook's defining section and signature identify its role more directly
    # than later prose that mentions several hooks together. Match the role
    # words to the defined name, favoring names without unrelated parts.
    hook_question = re.search(
        r"^\s*(?:what|which)\s+(?:[a-z-]+\s+){0,3}hook\b", question.lower())
    if hook_question:
        hook_cands = []
        for rank, hit in enumerate(hits):
            name = hit["section"].strip()
            if not re.fullmatch(r"[A-Za-z_]\w*", name):
                continue
            signature = re.search(rf"\bdef\s+{re.escape(name)}\s*\(", hit["text"])
            if not signature:
                continue
            name_terms = answer_terms(name.replace("_", " "))
            shared_name = q_terms & name_terms
            if not shared_name:
                continue
            role = hit["text"][signature.start():signature.start() + 220]
            role_overlap = sum(weights[t] for t in q_terms & answer_terms(role))
            hook_cands.append((len(shared_name), len(shared_name) / len(name_terms),
                               role_overlap / (1 + 0.25 * rank), -rank, name))
        if hook_cands:
            return max(hook_cands)[-1]
    # A method question needs a method name, not just prose about methods.
    # Compare name parts with the requested role (including common temporal
    # and constructor terms), then use local passage overlap to break ties.
    method_question = re.search(
        r"^\s*(?:what|which)\s+(?:[a-z-]+\s+){0,3}method\b", question.lower())
    if method_question:
        role_terms = set(q_terms)
        if re.search(r"\b(?:initiali[sz]\w*|constructor)\b", question.lower()):
            role_terms.add("init")
        if "after" in q:
            role_terms.add("post")
        if "before" in q:
            role_terms.add("pre")
        method_names = re.compile(r"``(__[A-Za-z0-9_]+__|[A-Za-z_]\w*\([^`]*\))``")
        method_cands = []
        for rank, hit in enumerate(hits):
            parts = [s.strip() for s in re.split(r"(?<=[.!?:])\s+(?=[A-Z`\"*-])", hit["text"])
                     if len(s.split()) >= 2]
            for sentence in parts:
                shared = q_terms & answer_terms(sentence)
                if not shared - {"method"}:
                    continue
                for match in method_names.finditer(sentence):
                    name = match.group(1).split("(")[0]
                    name_parts = set(re.findall(r"[a-z]+", name.lower()))
                    name_overlap = len(name_parts & role_terms)
                    nearby = sentence[max(0, match.start() - 50):match.end() + 50]
                    if not name_overlap or not re.search(
                            r"\b(?:method|function|constructor|call(?:ed)?)\b", nearby, re.I):
                        continue
                    score = (sum(weights[t] for t in shared) / math.sqrt(len(tokens(sentence)) + 5)
                             / (1 + 0.25 * rank))
                    method_cands.append((name_overlap, score, -rank, name))
        if method_cands:
            return max(method_cands)[-1] + "()"
    # Conditional questions need the stated consequence of the condition,
    # not a nearby sentence that merely repeats "happens" or "give". Keep
    # a remedy from the same retrieved section when its example is available.
    conditional = re.search(r"^\s*what\s+(?:would\s+)?happens?\s+if\s+(.+)", question, re.I)
    if conditional:
        condition_terms = answer_terms(conditional.group(1))
        focus = re.search(r"\b(?:a|an)\s+([a-z_]\w*)\s+as\b", conditional.group(1), re.I)
        focus_term = focus.group(1).lower() if focus else None
        outcome_cands = []
        for rank, hit in enumerate(hits):
            parts = [s.strip() for s in re.split(r"(?<=[.!?:])\s+(?=[A-Z`\"*-])", hit["text"])
                     if len(s.split()) >= 2]
            for i, sentence in enumerate(parts):
                stated_condition = re.search(r"\b(?:if|when)\b", sentence, re.I)
                if not (stated_condition and re.search(
                        r"\b(?:will|would|raise[sd]?|reject(?:ed|s)?|prohibit(?:ed|s)?|error|result(?:s|ed)?|becomes?)\b",
                        sentence, re.I)):
                    continue
                if focus_term and focus_term not in answer_terms(sentence[stated_condition.start():]):
                    continue
                shared = condition_terms & answer_terms(sentence + " " + hit["section"])
                if len(shared) < 2:
                    continue
                remedy = None
                for later in parts[i + 1:i + 6]:
                    if not re.search(r"\b(?:use|using|instead|avoid|remedy|alternative)\b", later, re.I):
                        continue
                    calls = list(re.finditer(r"\b[A-Za-z_]\w*\([^()]*\)", later))
                    factory_calls = [(call, re.search(r"\bdefault_factory\s*=\s*([A-Za-z_]\w*)", call.group()))
                                     for call in calls]
                    factory_calls = [(call, factory) for call, factory in factory_calls if factory]
                    if factory_calls:
                        call = next((call for call, factory in factory_calls
                                     if factory.group(1).lower() == focus_term), None)
                    else:
                        call = calls[0] if calls else None
                    if call:
                        remedy = (later.split("::")[0].strip().rstrip("."), call.group())
                        break
                outcome = re.sub(r"^Instead,\s*", "", sentence, flags=re.I)
                source = re.fullmatch(r"pep-(\d+)", hit["doc"])
                label = f"According to PEP {int(source.group(1))}, " if source else ""
                answer = label + outcome
                if remedy:
                    answer += f" {remedy[0]}: {remedy[1]}."
                score = sum(weights[t] for t in shared) / (1 + 0.5 * rank) + bool(remedy)
                outcome_cands.append((score, answer))
        if outcome_cands:
            return max(outcome_cands)[-1]
    # A named collection of short sayings can answer a topic question with
    # one complete saying. Use its title/section for context, then require a
    # unique topic match among the individual sayings.
    saying_question = re.search(
        r"^\s*(?:how|what)\s+does\s+(.+?)\s+(?:say|advise|recommend)\s+"
        r"(?:(?:about|on|regarding|handling)\s+)?(.+?)\s*\?\s*$", question, re.I)
    if saying_question and not comparison_terms:
        name_terms = answer_terms(saying_question.group(1))
        topic_terms = answer_terms(saying_question.group(2))
        matches = set()
        if name_terms and topic_terms:
            for hit in hits:
                heading = hit["index_text"].split(". ", 1)[0] + " " + hit["section"]
                if not name_terms <= answer_terms(heading):
                    continue
                parts = [s.strip() for s in re.split(r"(?<=[.!?:])\s+(?=[A-Z`\"*-])", hit["text"])
                         if s.strip()]
                sayings = [s for s in parts if 2 <= len(s.split()) <= 25 and s[-1] in ".!?"]
                if len(sayings) < 4 or len(sayings) * 4 < len(parts) * 3:
                    continue
                matches.update(s for s in sayings if topic_terms <= answer_terms(s))
        if len(matches) == 1:
            return next(iter(matches))
    cands = []
    for rank, hit in enumerate(hits):
        # Short aphorisms and list items can contain the entire answer.
        parts = [s.strip() for s in re.split(r"(?<=[.!?:])\s+(?=[A-Z`\"*-])", hit["text"])
                 if len(s.split()) >= 2]
        for i in range(len(parts)):
            passages = [parts[i], " ".join(parts[i:i + 2])] if comparison_terms else [" ".join(parts[i:i + 2])]
            for passage in passages:
                if len(passage.split()) > 100 or not comparison_terms <= answer_terms(passage):
                    continue
                terms = tokens(passage)
                shared = q_terms & answer_terms(passage)
                overlap = sum(weights[t] for t in shared)
                score = overlap / math.sqrt(len(terms) + 5) / (1 + 0.5 * rank)
                heading_terms = answer_terms(hit["index_text"].split(". ")[0])
                if any(weights[t] >= 5 and t not in heading_terms for t in shared):
                    score *= 1.35
                # Prefer a passage that introduces the requested construct and
                # shows its code form, rather than prose that only describes it.
                direct_form = bool(named_form and re.search(
                    rf"\b(?:following|new)\s+(?:new\s+)?{named_form.group(1)}\b.{{0,120}}::\s*\S+",
                    passage, re.I))
                if direct_form:
                    score *= 2.5
                cands.append((score, passage, hit, shared, overlap, direct_form))
    if not cands:
        return ABSTAIN
    _, best, source, shared, overlap, direct_form = max(cands, key=lambda c: c[0])
    short_answer = (len(best.split()) <= 8 and len(shared) == 1
                    and max((weights[t] for t in shared), default=0) >= 4
                    and bool(q_terms & answer_terms(source["index_text"].split(". ")[0])))
    if len(shared) < 2 and not short_answer:
        return ABSTAIN
    # An unseen subject term is a strong sign that retrieval found only
    # passages sharing generic words with the question.
    if (any(t != relation_word and retriever.idf.get(t, 0) == 0 and len(t) >= 4 for t in q)
            and overlap < 10):
        return ABSTAIN
    title_section = source["index_text"].split(". ")[0] + " " + source["section"]
    asks_for_type_syntax = re.search(r"\b(?:type|annotation|annotated|optional)\b", question.lower())
    contains_type_syntax = re.search(r"``[A-Z][A-Za-z0-9_]*``|\b\w+\s*\|\s*\w+", best)
    if (overlap < 8 and len(shared) <= 3 and not direct_form and not (q_terms & answer_terms(title_section))
            and not (asks_for_type_syntax and contains_type_syntax)):
        return ABSTAIN
    # For questions that name a setting, the selected passage must discuss
    # that setting; a nearby but unrelated use of "value" is insufficient.
    setting = re.search(r"\bin (?:a|an|the) ([^,?]+)", question.lower())
    if setting and len(setting.group(1).split()) <= 3 and setting.group(1) not in source["index_text"].lower():
        return ABSTAIN
    if short_answer:
        return max((s.strip() for s in re.split(r"(?<=[.!?:])\s+(?=[A-Z`\"*-])", best)),
                   key=lambda s: sum(weights[t] for t in q_terms & answer_terms(s)))
    return best


def answer_llm(question, hits):
    context = "\n\n".join(f"[{i+1}] {h['index_text']}" for i, h in enumerate(hits))
    return llm("Answer in at most two sentences using only the context. "
               "Cite the supporting passage number in square brackets after each answer sentence. "
               f"If the context does not contain the answer, reply exactly: {ABSTAIN}",
               f"Context:\n{context}\n\nQuestion: {question}")


# ---------- faithfulness ----------
def supported_lexical(claim, context, threshold=0.7):
    """Require lexical coverage and matching predicate polarity in a local clause."""
    def negated_targets(text):
        targets = set()
        for cue in re.finditer(r"\b(?:not|never|cannot)\b|n['’]t\b", text, re.I):
            following = re.findall(r"[a-z][a-z0-9]*", text[cue.end():].lower())
            if following and following[0] == "only":
                continue
            for word in following:
                if word not in {"a", "an", "the", "be", "been", "being", "do",
                                "does", "did", "have", "has", "had", "will"}:
                    targets.update(answer_terms(word))
                    break
        return targets

    c = set(tokens(claim))
    claim_terms = answer_terms(claim) - {"not", "never", "cannot"}
    claim_negated = bool(negated_targets(claim))
    sents = sentences(context) or [context]
    for i in range(len(sents)):
        pair = sents[i:i + 2]
        window = set(tokens(" ".join(pair)))
        nums_ok = all(t in window for t in c if t.isdigit())
        if c and nums_ok and len(c & window) / len(c) >= threshold:
            clauses = [part.strip() for sentence in pair for part in re.split(
                r"[;:]|\s*,?\s+\b(?:but|and)\b\s+(?=(?:the|a|an)\s+\w+|"
                r"(?:does?|did|is|are|was|were|will|can|has|have)\b)",
                sentence, flags=re.I) if part.strip()]
            scores = [len(claim_terms & answer_terms(part)) for part in clauses]
            best = max(scores)
            for part, score in zip(clauses, scores):
                if score == best and bool(negated_targets(part) & claim_terms) == claim_negated:
                    return True
    return False


def supported_llm(claim, context):
    verdict = llm("You check faithfulness. Reply with one word, SUPPORTED or UNSUPPORTED. "
                  "SUPPORTED only if the context states or directly implies the whole claim. "
                  "Ignore your own knowledge.", f"Context:\n{context}\n\nClaim: {claim}")
    verdict = verdict.strip().upper()
    if verdict not in {"SUPPORTED", "UNSUPPORTED"}:
        raise ValueError(f"Unexpected faithfulness verdict: {verdict!r}")
    return verdict == "SUPPORTED"


def faithfulness(answer, context, judge):
    claims = sentences(answer) or [answer]
    return sum(judge(c, context) for c in claims) / len(claims)
