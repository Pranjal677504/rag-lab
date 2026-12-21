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
_SUBJECT = re.compile(
    rf"\b(?:does|do|did|must|can|should|will)\s+((?:(?:the|a|an|its)\s+)?"
    rf"(?:[\w.`/-]+\s+){{0,4}}?[\w.`/-]+)\s+({_ACTION_RE})\b", re.I)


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
        actor = _SUBJECT.search(chunk)
        subject = re.sub(r"^(?:the|a|an|its)\s+", "", actor.group(1), flags=re.I) if actor else ""
        if not subject:
            target = re.search(r"\bhappens?\s+to\s+(?:the|a|an)\s+([^,?]+)", chunk, re.I)
            subject = target.group(1).strip() if target else ""
        if not subject:
            target = re.search(r"\bfor\s+(.+?)\s+in\s+(?:a|an|the)\b", chunk, re.I)
            subject = target.group(1).strip() if target else ""
        if not subject:
            symbols = re.findall(r"![A-Za-z]\b", chunk)
            subject = " ".join(symbols) if symbols else ""
        subject = subject or first_subject
        first_subject = first_subject or subject
        condition = re.search(
            r"\b(?:if|when|unless|while|during)\s+(?!do\b|does\b|did\b|is\b|are\b)"
            r"(.+?)(?=,|\?|$)", chunk, re.I)
        condition_text = condition.group(1) if condition else (shared_condition.group(1) if shared_condition else "")
        condition_negative = bool(re.search(r"\b(?:not|never|unless)\b", condition_text, re.I))
        condition_terms = _terms(condition_text) - _CONDITION_VERBS - {"not", "never", "unless"}
        object_match = re.search(r"\bto\s+(?:its|the|a|an)\s+([\w-]+(?:\s+[\w-]+){0,2})", chunk, re.I)
        object_terms = _terms(object_match.group(1)) if object_match else set()
        lower = chunk.lower()
        if re.search(r"\bwhy\b", lower):
            kind = "cause"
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
                           frozenset(object_terms),
                           frozenset(_terms(scope.group(1))) if scope else frozenset(),
                           actor.group(2).lower() if actor else ""))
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


def _spans(hits):
    spans = []
    for rank, hit in enumerate(hits[:5], 1):
        heading = hit.get("section", "") + " " + hit.get("index_text", "").split(". ", 1)[0]
        pieces = _sentences(hit["text"])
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


def _support(part, span):
    text = span.text
    terms = _terms(text)
    actor_action = _actor_action(part, text)
    if not part.subject_terms or not part.subject_terms <= terms | span.heading_terms:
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
    if not _DIRECT.search(text) and not actor_action:
        return None
    if part.kind == "cause":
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
