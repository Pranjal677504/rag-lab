"""Optional, conservative evidence coverage over already retrieved passages.

This is a lexical rule selector, not a semantic entailment model. It only uses
the supplied hits and returns the source text that supports its answer.
"""

from dataclasses import dataclass
from itertools import product
import re

import raglab as R


_QUESTION_WORDS = {"what", "which", "where", "when", "why", "how", "does", "do",
                   "did", "must", "can", "should", "would", "will", "happen",
                   "happens", "happened", "kind", "type", "result", "outcome"}
_CONDITION_VERBS = {"list", "specify", "contain", "include", "give", "happen",
                    "occur", "arrive", "receive", "use", "set", "be"}
_ACTION_WORDS = ("do", "use", "identify", "sort", "emit", "send", "call", "return",
                 "raise", "close", "open", "bind", "contain", "include", "provide",
                 "produce", "check", "convert", "rank", "mark", "enable", "store",
                 "discard", "reject", "accept", "apply", "change", "follow", "shut")
_ACTION_RE = "|".join(_ACTION_WORDS)
_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z`\"*(-]|\.\.\s+note::)|\s+(?=-\s+[A-Z`])")
_LIST_BOUNDARY = re.compile(r"(?<=[;:])\s+(?=[*-]\s+\S)")
_DIRECT = re.compile(
    r"\b(?:is|are|was|were|must|shall|will|can|cannot|should|would|"
    r"returns?|raises?|calls?|emits?|sends?|stores?|rejects?|accepts?|"
    r"discards?|closes?|opens?|binds?|applies?|follows?|precedes?|"
    r"contains?|provides?|requires?|means?|identifies?)\b", re.I)
_CAUSE = re.compile(r"\b(?:because|due to|caused by|so that|in order to|to (?:prevent|preserve|avoid))\b", re.I)
_ORDER = re.compile(r"\b(?:before|after|ahead of|preced\w*|follow\w*|later than|earlier than)\b", re.I)
_ERROR = re.compile(r"\b(?:[A-Za-z_]*(?:Error|Exception)|error|exception)\b")
_LOCATION = re.compile(r"\b(?:directory|path|folder|location|prefix|scope|inside|outside)\b", re.I)
_EMISSION = re.compile(r"\b(?:emit\w*|send\w*|transmit\w*|broadcast\w*|signal\w*)\b", re.I)
_TIMING = re.compile(r"\b(?:before|after|during|when|first|then|later|earlier|once)\b", re.I)
_NEGATION = re.compile(r"\b(?:not|never|cannot|no)\b|n['’]t\b", re.I)
_NUMBER_WORDS = {"zero", "one", "two", "three", "four", "five", "six", "seven",
                 "eight", "nine", "ten", "eleven", "twelve", "single", "double"}
_REFERENCE_LABELS = {"pep", "guide", "section", "chapter", "figure", "table", "example", "version"}
_CONDITION_CUE = re.compile(r"\b(?:unless|except|only if|provided that|on condition that)\b", re.I)
_EXCEPTION_TYPE = re.compile(
    r"\b[A-Z][A-Za-z_0-9]*(?:Error|Exception)\b|"
    r"\b(?:raise\w*|expose\w*)\s+(?:its|an?|the)?\s*`*([A-Z][A-Za-z_0-9]+)")
_SUBJECT = re.compile(
    rf"\b(?:does|do|did|must|can|should|will)\s+((?:(?:the|a|an|its)\s+)?"
    rf"(?:[\w.`/-]+\s+){{0,4}}?[\w.`/-]+)\s+({_ACTION_RE})\b", re.I)
_SUBJECT_PREDICATES = _ACTION_RE + "|list|pass|reach|surround|make|hold|annotate|take"
_MODAL_SUBJECT = re.compile(
    rf"\b(?:may|can|could|should|must|will|would|does|do|did)\s+"
    rf"((?:(?:the|a|an|its)\s+)?(?:[\w.'/-]+\s+){{0,5}}?[\w.'/-]+)"
    rf"\s+({_SUBJECT_PREDICATES})\b", re.I)
_NAMED_SUBJECT = re.compile(
    r"\b__(?:[A-Za-z][A-Za-z_0-9]*)__\b|"
    r"\b[A-Za-z_][A-Za-z_0-9]*\[\]|"
    r"\b[A-Za-z_][A-Za-z_0-9]*(?:\.[A-Za-z_][A-Za-z_0-9]*)+\b")
_LIST_HEAD = re.compile(
    r"^[*-]\s+(?:(?:the|a|an)\s+)?`*"
    r"(__[A-Za-z][A-Za-z_0-9]*__|[A-Za-z_][A-Za-z_0-9]*\[\]|"
    r"[A-Za-z_][A-Za-z_0-9]*(?:\.[A-Za-z_][A-Za-z_0-9]*)+)", re.I)
_LIST_ASSERTION = re.compile(r"\bpoints?\s+(?:at|to)\b", re.I)


def _question_subject(chunk):
    """Find the named entity or noun phrase whose behavior is requested."""
    actor = _SUBJECT.search(chunk)
    if actor:
        return re.sub(r"^(?:the|a|an|its)\s+", "", actor.group(1), flags=re.I), actor.group(2).lower()
    target = re.search(
        r"\b(?:which|what)\s+((?:[\w-]+\s+){0,4}[\w-]+)\s+"
        r"(?:stores?|holds?|reach(?:es)?|contains?|lists?|identifies?)\b", chunk, re.I)
    if target and not re.search(r"\b(?:may|can|could|should|must|will|would|does|do|did)\b",
                                target.group(1), re.I):
        return target.group(1).strip(), ""
    named = _NAMED_SUBJECT.findall(chunk)
    if named:
        return " and ".join(dict.fromkeys(named)), ""
    actor = _MODAL_SUBJECT.search(chunk)
    if actor:
        subject = re.sub(r"^(?:the|a|an|its)\s+", "", actor.group(1), flags=re.I)
        subject = re.split(r"\b(?:installed|defined|provided|used)\s+by\b|\b(?:that|which)\b",
                           subject, maxsplit=1, flags=re.I)[0].strip()
        return subject, ""
    counted = re.search(rf"\bhow many\s+(.+?)\s+(?:{_SUBJECT_PREDICATES})\b", chunk, re.I)
    if counted:
        return counted.group(1).strip(), ""
    target = re.search(r"\bhappens?\s+to\s+(?:the|a|an)\s+([^,?]+)", chunk, re.I)
    if target:
        return target.group(1).strip(), ""
    target = re.search(r"\bfor\s+(.+?)\s+in\s+(?:a|an|the)\b", chunk, re.I)
    if target:
        return target.group(1).strip(), ""
    symbols = re.findall(r"![A-Za-z]\b", chunk)
    return " ".join(symbols), ""


@dataclass(frozen=True)
class EvidenceLink:
    part: str
    rank: int
    doc: str
    section: str
    start: int
    end: int
    span: str


@dataclass(frozen=True)
class CoverageResult:
    answer: str
    evidence: tuple[EvidenceLink, ...] = ()
    missing_parts: tuple[str, ...] = ()
    reason: str = ""


@dataclass(frozen=True)
class _Part:
    text: str
    kind: str
    subject: str
    subject_terms: frozenset[str]
    condition_terms: frozenset[str]
    condition_negative: bool
    object_terms: frozenset[str]
    excludes_object: bool
    scope_terms: frozenset[str]
    requested_verb: str


@dataclass(frozen=True)
class _Span:
    rank: int
    doc: str
    section: str
    start: int
    end: int
    text: str
    heading_terms: frozenset[str]

    @property
    def key(self):
        return self.rank, self.start, self.end


def _terms(text):
    """Use the existing token rules, with a few spelling variants for matching."""
    terms = set(R.answer_terms(text))
    for word in R.tokens(text):
        if len(word) > 4 and word.endswith("ed"):
            terms.add(word[:-1])
        if len(word) > 5 and word.endswith("ing"):
            terms.add(word[:-3])
    terms.update(m.group().replace("-", "").lower()
                 for m in re.finditer(r"\b[A-Za-z]+(?:-[A-Za-z]+)+\b", text))
    for match in re.finditer(r"\.([A-Za-z]+)N\b", text):
        terms.discard(match.group(1).lower() + "n")
        terms.add(match.group(1).lower())
    terms.update(m.group().lower() for m in re.finditer(r"![A-Za-z]\b", text))
    return terms


def _question_parts(question):
    question = question.strip()
    shared_condition = re.match(r"^(?:if|when|while|during)\s+(.+?),", question, re.I)
    if not shared_condition:
        shared_condition = re.match(
            r"^with\s+(.+),\s+(?:what|which|how|does|do|can)\b", question, re.I)
    scope = re.match(r"^(?:in|for)\s+(.+?),", question, re.I)
    chunks = re.split(
        r"(?:,\s+and\s+|\?\s+)(?=(?:what|which|where|when|why|how|does|do|is|are|can)\b)",
        question, flags=re.I)
    if len(chunks) == 1 and re.search(r"\s+versus\s+when\s+", question, re.I):
        chunks = re.split(r"\s+versus\s+(?=when\b)", question, maxsplit=1, flags=re.I)
    first_subject = ""
    parts = []
    for chunk in chunks:
        chunk = chunk.strip().rstrip("?")
        subject, requested_verb = _question_subject(chunk)
        subject = subject or first_subject
        first_subject = first_subject or subject
        condition = re.search(
            r"\b(?:if|when|unless|while|during)\s+(?!do\b|does\b|did\b|is\b|are\b)"
            r"(.+?)(?=,|\?|$)", chunk, re.I)
        condition_text = condition.group(1) if condition else (shared_condition.group(1) if shared_condition else "")
        condition_negative = bool(re.search(r"\b(?:not|never|unless)\b", condition_text, re.I))
        condition_terms = _terms(condition_text) - _CONDITION_VERBS - {"not", "never", "unless"}
        object_source = re.sub(r"\baccording to\b.*$", "", chunk, flags=re.I)
        object_match = re.search(r"\bto\s+(?:its|the|a|an)\s+([\w-]+(?:\s+[\w-]+){0,2})",
                                 object_source, re.I)
        excludes_object = False
        if not object_match:
            object_match = re.search(r"\bother than\s+(?:a|an|the)\s+"
                                     r"([\w-]+(?:\s+[\w-]+){0,2})", chunk, re.I)
            excludes_object = bool(object_match)
        if not object_match:
            object_match = re.search(r"\bcontains?\s+([\w-]+(?:\s+[\w-]+){0,3})"
                                     r"(?=,|\?|$)", chunk, re.I)
        object_terms = _terms(object_match.group(1)) if object_match else set()
        lower = chunk.lower()
        if re.search(r"\bwhy\b", lower):
            kind = "cause"
        elif re.search(r"\bunder what\s+(?:exception|condition|circumstance|case)\b", lower):
            kind = "condition"
        elif re.search(r"\bhow many\b|\bhow much\b|\bnumeric\b|\bwhat\s+(?:number|count)\b", lower):
            kind = "number"
        elif re.search(r"\b(?:what|which)\s+arguments?\b", lower):
            kind = "arguments"
        elif re.match(r"(?:may|can|could)\b", lower):
            kind = "permission"
        elif re.search(r"\balgorithm\b", lower):
            kind = "algorithm"
        elif re.search(r"\b(?:error|exception)\b", lower):
            kind = "error"
        elif re.search(r"\b(?:sort|ordering|relative)\b", lower):
            kind = "ordering"
        elif re.search(r"\b(?:where|location)\b", lower):
            kind = "location"
        elif re.search(r"\bsignal\b", lower):
            kind = "signal"
        elif re.search(r"\bwhat\s+do\b.*\bcall\b", lower):
            kind = "call"
        elif re.search(r"\bwhen\b.*\b(?:occur|happen|apply)\b", lower):
            kind = "timing"
        elif re.search(r"\b(?:kind|type)\s+of\b", lower):
            kind = "type"
        else:
            kind = "effect"
        parts.append(_Part(chunk, kind, subject, frozenset(_terms(subject)),
                           frozenset(condition_terms), condition_negative,
                           frozenset(object_terms), excludes_object,
                           frozenset(_terms(scope.group(1))) if scope else frozenset(),
                           requested_verb))
    return parts


def _sentences(text):
    pieces = []
    start = 0
    for boundary in _SPLIT.finditer(text):
        left = text[start:boundary.start()]
        if left.strip():
            a = start + len(left) - len(left.lstrip())
            b = boundary.start() - len(left) + len(left.rstrip())
            pieces.append((a, b, text[a:b]))
        start = boundary.end()
    left = text[start:]
    if left.strip():
        a = start + len(left) - len(left.lstrip())
        b = len(text.rstrip())
        pieces.append((a, b, text[a:b]))
    return pieces


def _passage_pieces(text):
    """Split flattened lists while retaining each item's full source offsets."""
    pieces = []
    for start, end, sentence in _sentences(text):
        segment_start = start
        for boundary in _LIST_BOUNDARY.finditer(sentence):
            segment_end = start + boundary.start()
            if text[segment_start:segment_end].strip():
                pieces.append((segment_start, segment_end,
                               text[segment_start:segment_end]))
            segment_start = start + boundary.end()
        if text[segment_start:end].strip():
            pieces.append((segment_start, end, text[segment_start:end]))
    return pieces


def _spans(hits):
    spans = []
    for rank, hit in enumerate(hits[:5], 1):
        heading = hit.get("section", "") + " " + hit.get("index_text", "").split(". ", 1)[0]
        pieces = _passage_pieces(hit["text"])
        for i, (start, end, sentence) in enumerate(pieces):
            if 2 <= len(sentence.split()) <= 80:
                spans.append(_Span(rank, hit.get("doc", ""), hit.get("section", ""),
                                   start, end, sentence, frozenset(_terms(heading))))
            if i + 1 < len(pieces):
                pair_end = pieces[i + 1][1]
                pair = hit["text"][start:pair_end]
                if len(pair.split()) <= 80:
                    spans.append(_Span(rank, hit.get("doc", ""), hit.get("section", ""),
                                       start, pair_end, pair, frozenset(_terms(heading))))
    return spans


def _actor_action(part, text):
    subject_words = list(R.tokens(part.subject))
    if not subject_words:
        return None
    return re.search(rf"\b{re.escape(subject_words[-1])}\b\s+"
                     r"(?:(?:must|shall|will|can|should|does|do|did)\s+)?"
                     r"(?:(?P<neg>not|never)\s+)?(?P<verb>[A-Za-z]+)\b", text, re.I)


def _subject_in_evidence(part, text):
    """Tie the requested subject to a local assertion, not a passage heading."""
    sentences = [sentence for _, _, sentence in _sentences(text)]
    for index, sentence in enumerate(sentences):
        if not part.subject_terms <= _terms(sentence):
            continue
        next_sentence = sentences[index + 1] if index + 1 < len(sentences) else ""
        refers_back = bool(re.match(r"(?:these|those|this|it|they)\b", next_sentence, re.I))
        if part.requested_verb and part.requested_verb not in {"do", "use", "identify", "sort"}:
            if _terms(part.requested_verb) & _terms(sentence):
                return True
            if refers_back and _terms(part.requested_verb) & _terms(next_sentence):
                return True
        elif _DIRECT.search(sentence) or _actor_action(part, sentence) or refers_back:
            return True
    return False


def _numeric_evidence(part, text):
    quantity = re.search(
        rf"\b(?:numeric|how many|how much)\s+(.+?)\s+"
        rf"(?:must|does|do|did|can|should|will|is|are|{_SUBJECT_PREDICATES})\b",
        part.text, re.I)
    quantity = quantity.group(1) if quantity else part.subject
    quantity_terms = _terms(quantity)
    quantity_words = R.tokens(quantity)
    if not quantity_terms or not quantity_words:
        return False
    head = next(iter(R.answer_terms(quantity_words[-1])), "")
    numeric_statements = 0
    for _, _, sentence in _sentences(text):
        if not quantity_terms <= _terms(sentence):
            continue
        words = re.findall(r"[A-Za-z_]+|\d+(?:\.\d+)?", sentence.lower())
        heads = [i for i, word in enumerate(words) if head in R.answer_terms(word)]
        values = [i for i, word in enumerate(words)
                  if (word in _NUMBER_WORDS or re.fullmatch(r"\d+(?:\.\d+)?", word))
                  and not (i and words[i - 1] in _REFERENCE_LABELS and head != words[i - 1])]
        if any(abs(i - j) <= 3 for i in heads for j in values):
            numeric_statements += 1
    return numeric_statements >= (2 if re.search(r"\bversus\b", part.text, re.I) else 1)


def _argument_evidence(part, text):
    if not re.search(r"\barguments?\b", text, re.I):
        return False
    contrast = re.search(r"\bafter\s+(.+?)\s+versus\s+(.+)$", part.text, re.I)
    if not contrast:
        return True
    first = re.split(r"\b(?:of|in|for|to)\b", contrast.group(1), maxsplit=1, flags=re.I)[0]
    sentences = [sentence for _, _, sentence in _sentences(text)]
    return all(any(_terms(arm) <= _terms(sentence) and
                   re.search(r"\barguments?\b", sentence, re.I)
                   for sentence in sentences)
               for arm in (first, contrast.group(2)))


def _support(part, span):
    text = span.text
    terms = _terms(text)
    actor_action = _actor_action(part, text)
    # A heading alone may name the requested subject while the passage states
    # a similar fact about someone else. Require the subject in the evidence
    # text (which may be a two-sentence span with immediate context).
    if not part.subject_terms or not _subject_in_evidence(part, text):
        return None
    if part.scope_terms and not part.scope_terms & (terms | span.heading_terms):
        return None
    if re.search(r"\b(?:whether|debate|suggestion)\b", text, re.I):
        return None
    if part.condition_terms:
        if not part.condition_terms <= terms | span.heading_terms:
            return None
        stated_condition = re.search(r"\b(if|when|unless)\b([^,.;:]+)", text, re.I)
        negative_condition = bool(stated_condition and
                                  (stated_condition.group(1).lower() == "unless"
                                   or _NEGATION.search(stated_condition.group(2))))
        if part.condition_negative != negative_condition:
            return None
    if part.object_terms and not part.object_terms <= terms:
        return None
    if part.excludes_object and not any(
            part.object_terms <= _terms(sentence) and _NEGATION.search(sentence)
            for _, _, sentence in _sentences(text)):
        return None
    if not _DIRECT.search(text) and not actor_action:
        return None
    if part.kind == "number":
        if not _numeric_evidence(part, text):
            return None
    elif part.kind == "condition":
        if not _CONDITION_CUE.search(text):
            return None
    elif part.kind == "arguments":
        if not _argument_evidence(part, text):
            return None
    elif part.kind == "permission":
        requested = _MODAL_SUBJECT.search(part.text)
        if requested and not part.excludes_object and not (_terms(requested.group(2)) & terms):
            return None
    elif part.kind == "cause":
        cause = _CAUSE.search(text)
        if not cause:
            return None
        event_clause = re.split(r"[.;]", text[:cause.start()])[-1]
        asked_event = re.split(r"\b(?:if|when|during)\b", part.text, maxsplit=1, flags=re.I)[0]
        if bool(_NEGATION.search(event_clause)) != bool(_NEGATION.search(asked_event)):
            return None
    elif part.kind == "location":
        if not _LOCATION.search(text):
            return None
        subject_tail = list(R.tokens(part.subject))[-1]
        if not re.search(rf"\b{re.escape(subject_tail)}\b.{{0,85}}"
                         r"\b(?:is|means|identifies?|points? to|refers? to)\b"
                         r".{0,85}\b(?:directory|path|folder|location|scope)\b", text, re.I):
            return None
    elif part.kind == "ordering":
        if not _ORDER.search(text):
            return None
        if "next" in _terms(part.text) and not re.search(r"\b(?:next|subsequent|following)\b", text, re.I):
            return None
    elif part.kind == "error":
        if not _ERROR.search(text):
            return None
        if re.search(r"\b(?:what|which)\s+exception\b", part.text, re.I) and not _EXCEPTION_TYPE.search(text):
            return None
    elif part.kind == "algorithm":
        if not re.search(r"\balgorithm\b", text, re.I):
            return None
    elif part.kind == "signal":
        if not _EMISSION.search(text):
            return None
    elif part.kind == "call":
        if not re.search(r"\bcalls?\b[^.!?]{0,50}\b[A-Za-z_]+\(\)", text, re.I):
            return None
    elif part.kind == "timing":
        if not _TIMING.search(text):
            return None
    elif part.kind == "effect":
        # A subject and its object in a log are not an asserted action by it.
        if not actor_action and not re.search(r"\b(?:must|shall|will|cannot)\s+\w+", text, re.I):
            return None
        if actor_action and actor_action.group("verb").lower() in {"is", "are", "was", "were", "has", "have"}:
            return None
    if part.requested_verb and part.requested_verb not in {"do", "use", "identify", "sort"}:
        verb = part.requested_verb
        if not (_terms(verb) & terms):
            return None
    directness = 1 + int(part.subject_terms <= terms) + int(bool(part.condition_terms))
    if re.search(r"\b(?:must|shall|is|are|will|if|when|because)\b", text, re.I):
        directness += 1
    overlap = len((_terms(part.text) - _QUESTION_WORDS) & terms)
    return directness, overlap


def _action_signature(part, span):
    action = _actor_action(part, span.text)
    if not action:
        return None
    return next(iter(R.answer_terms(action.group("verb"))), ""), bool(action.group("neg"))


def _list_definition_answer(question, parts, spans):
    """Assemble explicit definitions of distinct requested names in one list."""
    if not re.search(r"\b(?:what|which|how)\b.*\b(?:hold|mean|represent|refer to|"
                     r"point to|contain|store|defined)\b", question, re.I):
        return None
    identifiers = list(dict.fromkeys(_NAMED_SUBJECT.findall(question)))
    if len(identifiers) < 2:
        return None
    requested = set(identifiers)
    by_rank = {}
    for span in spans:
        match = _LIST_HEAD.match(span.text)
        if not match or match.group(1) not in requested or _LIST_BOUNDARY.search(span.text):
            continue
        if not (_DIRECT.search(span.text) or _LIST_ASSERTION.search(span.text)):
            continue
        if any(part.scope_terms and not part.scope_terms & span.heading_terms for part in parts):
            continue
        by_rank.setdefault(span.rank, {}).setdefault(match.group(1), []).append(span)
    complete = []
    for rank, entries in by_rank.items():
        if not all(len(entries.get(identifier, ())) == 1 for identifier in identifiers):
            continue
        chosen = [entries[identifier][0] for identifier in identifiers]
        complete.append((sum(len(span.text.split()) for span in chosen), rank, chosen))
    if not complete:
        return None
    _, _, chosen = min(complete)
    links = tuple(EvidenceLink(identifier, span.rank, span.doc, span.section,
                               span.start, span.end, span.text)
                  for identifier, span in zip(identifiers, chosen))
    return CoverageResult(" ".join(span.text for span in chosen), links,
                          reason="supported list definitions")


def select_answer(question, hits):
    """Return an auditable answer using only the supplied top-five hits.

    Each evidence link maps one requested part to an exact offset and span in
    its retrieved passage. Missing support causes an explicit abstention.
    """
    parts = _question_parts(question)
    spans = _spans(hits)
    choices = []
    missing = []
    for part in parts:
        options = []
        for span in spans:
            support = _support(part, span)
            if support:
                directness, overlap = support
                options.append((span, directness, overlap))
        options.sort(key=lambda option: (-option[1], len(option[0].text.split()),
                                         -option[2], option[0].rank, option[0].start))
        if not options:
            missing.append(part.text)
        elif part.kind in {"effect", "signal", "error"}:
            best_directness = options[0][1]
            signatures = {_action_signature(part, span) for span, directness, _ in options
                          if directness == best_directness}
            signatures.discard(None)
            if len(signatures) > 1:
                return CoverageResult(R.ABSTAIN, reason="conflicting evidence")
        choices.append(options[:12])
    if missing:
        listed = _list_definition_answer(question, parts, spans)
        if listed:
            return listed
        return CoverageResult(R.ABSTAIN, missing_parts=tuple(missing), reason="missing evidence")
    combinations = []
    for selected in product(*choices):
        spans_used = {option[0].key: option[0] for option in selected}
        if len({span.doc for span in spans_used.values()}) != 1 and any(
                not part.subject_terms <= _terms(option[0].text)
                for part, option in zip(parts, selected)):
            continue
        total_words = sum(len(span.text.split()) for span in spans_used.values())
        if total_words > 100:
            continue
        score = (sum(option[1] for option in selected), -total_words,
                 sum(option[2] for option in selected), -sum(option[0].rank for option in selected))
        combinations.append((score, selected))
    if not combinations:
        return CoverageResult(R.ABSTAIN, missing_parts=tuple(part.text for part in parts),
                              reason="incompatible evidence")
    _, selected = max(combinations, key=lambda item: item[0])
    unique = list(dict.fromkeys(option[0] for option in selected))
    answer = " ".join(span.text.strip() for span in unique)
    links = tuple(EvidenceLink(part.text, span.rank, span.doc, span.section,
                               span.start, span.end, span.text)
                  for part, (span, _, _) in zip(parts, selected))
    return CoverageResult(answer, links, reason="supported")
