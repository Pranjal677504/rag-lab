import unittest

import raglab as R
from evidence_coverage import select_answer


def hit(doc, text):
    return {"doc": doc, "section": "Rules", "text": text, "index_text": text}


class EvidenceCoverageTests(unittest.TestCase):
    def test_flattened_list_keeps_two_definitions_and_their_qualifiers(self):
        question = "For a brass timer, what do __phase__ and __delay__ hold?"
        phase = "* the ``__phase__`` attribute is the current stage, including paused intervals;"
        distractor = "* the ``__delay_hint__`` attribute is a display label, not a measured delay;"
        delay = "* the ``__delay__`` attribute is the wait in seconds, including fractions;"
        preface = "The inventory describes the brass timer and " + "routine catalog details " * 50
        source = preface + "with these attributes: " + " ".join((phase, distractor, delay))
        passage = hit("manual", source)
        passage["section"] = "Brass timer attributes"
        self.assertGreater(len(source.split()), 80)

        result = select_answer(question, [passage])
        self.assertEqual(result.answer, phase + " " + delay)
        self.assertEqual([link.part for link in result.evidence], ["__phase__", "__delay__"])
        for link in result.evidence:
            self.assertLessEqual(len(link.span.split()), 80)
            self.assertEqual(source[link.start:link.end], link.span)

        missing = hit("manual", preface + "with these attributes: " + phase + " " + distractor)
        missing["section"] = passage["section"]
        self.assertEqual(select_answer(question, [missing]).answer, R.ABSTAIN)

    def test_exception_condition_is_not_an_exception_type(self):
        condition_question = "Under what exception may the silver valve open?"
        type_question = "What exception does the silver valve raise when it jams?"
        condition = hit("manual", "The silver valve never opens. Unless a manual override is active.")
        named_type = hit("manual", "When it jams, the silver valve raises ValveError.")
        self.assertEqual(select_answer(condition_question, [condition]).answer, condition["text"])
        self.assertEqual(select_answer(condition_question, [named_type]).answer, R.ABSTAIN)
        self.assertEqual(select_answer(type_question, [named_type]).answer, named_type["text"])
        self.assertEqual(select_answer(type_question, [condition]).answer, R.ABSTAIN)

    def test_numeric_value_must_belong_to_requested_quantity(self):
        question = "Which numeric pressure limit must the silver pump use?"
        topical = hit("manual", "Guide 517 says the silver pump uses a pressure limit.")
        cited_number = hit("manual", "The silver pump uses the Guide 517 pressure limit, "
                           "which is unspecified.")
        direct = hit("manual", "The silver pump must use a pressure limit of 12 psi.")
        self.assertEqual(select_answer(question, [topical]).answer, R.ABSTAIN)
        self.assertEqual(select_answer(question, [cited_number]).answer, R.ABSTAIN)
        self.assertEqual(select_answer(question, [topical, direct]).answer, direct["text"])

    def test_numeric_contrast_needs_values_for_both_parts(self):
        question = "How many blank slots surround the upper panel versus the lower panel?"
        partial = hit("manual", "Surround the upper panel with two blank slots.")
        complete = hit("manual", partial["text"] +
                       " The lower panel is surrounded by a single blank slot.")
        self.assertEqual(select_answer(question, [partial]).answer, R.ABSTAIN)
        self.assertEqual(select_answer(question, [complete]).answer, complete["text"])

    def test_subject_survives_direct_conditional_and_contrastive_phrasings(self):
        direct = hit("manual", "When the blue lamp is lit, the cedar gate stores red tokens.")
        distractor = hit("manual", "When the blue lamp is lit, the willow gate stores red tokens.")
        distractor["section"] = "Cedar gate rules"
        distractor["index_text"] = "Cedar gate rules. " + distractor["text"]
        questions = (
            "What does the cedar gate store?",
            "Which tokens may the cedar gate store?",
            "If the blue lamp is lit, what does the cedar gate store?",
            "What does the cedar gate store versus the willow gate?",
        )
        for question in questions:
            with self.subTest(question=question):
                self.assertEqual(select_answer(question, [distractor, direct]).answer,
                                 direct["text"])
                self.assertEqual(select_answer(question, [distractor]).answer, R.ABSTAIN)

    def test_subject_and_requested_action_must_share_a_clause(self):
        question = "What does the cedar gate store?"
        off_topic = hit("manual", "The cedar gate opens at dawn. The willow gate stores red tokens.")
        self.assertEqual(select_answer(question, [off_topic]).answer, R.ABSTAIN)

    def test_requested_entity_is_not_replaced_by_a_named_object(self):
        question = "Which storage register holds a checksum of beacon.cfg?"
        off_topic = hit("manual", "The beacon.cfg file lists the gate's color and serial number.")
        self.assertEqual(select_answer(question, [off_topic]).answer, R.ABSTAIN)

    def test_other_than_requires_evidence_for_the_exclusion(self):
        question = "Can the cedar gate store something other than a red token?"
        ordinary = hit("manual", "The cedar gate stores red tokens.")
        exclusion = hit("manual", "The cedar gate cannot store any token that is not red.")
        self.assertEqual(select_answer(question, [ordinary]).answer, R.ABSTAIN)
        self.assertEqual(select_answer(question, [exclusion]).answer, exclusion["text"])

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
