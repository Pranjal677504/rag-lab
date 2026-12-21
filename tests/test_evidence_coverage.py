import unittest

import raglab as R
from evidence_coverage import select_answer


def hit(doc, text):
    return {"doc": doc, "section": "Rules", "text": text, "index_text": text}


class EvidenceCoverageTests(unittest.TestCase):
    def test_topical_distractor_loses_to_direct_cause(self):
        question = "Why does the amber beacon shut down during rain?"
        distractor = hit("guide", "The incident report discusses the amber beacon shutting down during rain.")
        direct = hit("guide", "The amber beacon shuts down during rain because water bridges its contacts.")
        result = select_answer(question, [distractor, direct])
        self.assertEqual(result.answer, direct["text"])
        self.assertEqual(result.evidence[0].rank, 2)
        self.assertEqual(select_answer(question, [distractor]).answer, R.ABSTAIN)
        negated = hit("guide", "The amber beacon does not shut down during rain because its case is sealed.")
        self.assertEqual(select_answer(question, [negated]).answer, R.ABSTAIN)

    def test_shortest_complete_evidence_beats_rank(self):
        question = "Why does the amber beacon shut down during rain?"
        long = hit("guide", "The amber beacon shuts down during rain because water bridges its contacts, "
                   "which are mounted beside the outer panel and inspected at every service interval.")
        short = hit("guide", "The amber beacon shuts down during rain because water bridges its contacts.")
        self.assertEqual(select_answer(question, [long, short]).answer, short["text"])

    def test_combines_two_supported_parts_from_supplied_hits(self):
        question = ("What signal does the silver rover emit when it overheats, "
                    "and what does the silver rover do to its camera when it overheats?")
        signal = hit("manual", "When it overheats, the silver rover emits a chime.")
        action = hit("supplement", "When it overheats, the silver rover disconnects its camera.")
        result = select_answer(question, [signal, action])
        self.assertIn(signal["text"], result.answer)
        self.assertIn(action["text"], result.answer)
        self.assertEqual([link.rank for link in result.evidence], [1, 2])
        self.assertEqual([link.span for link in result.evidence], [signal["text"], action["text"]])
        for link in result.evidence:
            self.assertEqual([signal, action][link.rank - 1]["text"][link.start:link.end], link.span)
        self.assertEqual(select_answer(question, [signal]).answer, R.ABSTAIN)

    def test_specific_exception_changes_answer(self):
        question = "What does the lunar archive do when a marked packet arrives?"
        general = hit("manual", "The lunar archive discards packets when they arrive.")
        exception = hit("manual", "If a marked packet arrives, the lunar archive stores it instead.")
        result = select_answer(question, [general, exception])
        self.assertEqual(result.answer, exception["text"])
        self.assertEqual(result.evidence[0].rank, 2)
        self.assertEqual(select_answer(question, [general]).answer, R.ABSTAIN)

    def test_unresolved_conflicting_actions_abstain(self):
        question = "What does the lunar archive do when a marked packet arrives?"
        first = hit("manual", "If a marked packet arrives, the lunar archive stores it.")
        second = hit("manual", "If a marked packet arrives, the lunar archive discards it.")
        result = select_answer(question, [first, second])
        self.assertEqual(result.answer, R.ABSTAIN)
        self.assertEqual(result.reason, "conflicting evidence")

    def test_preserves_negation_and_rejects_opposite_outcomes(self):
        question = "What does the lunar archive do when a marked packet arrives?"
        negative = hit("manual", "When a marked packet arrives, the lunar archive does not store it.")
        positive = hit("manual", "When a marked packet arrives, the lunar archive stores it.")
        self.assertEqual(select_answer(question, [negative]).answer, negative["text"])
        self.assertEqual(select_answer(question, [negative, positive]).answer, R.ABSTAIN)
