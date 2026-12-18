import json
import pathlib
import unittest
from unittest.mock import patch

import raglab as R


ROOT = pathlib.Path(__file__).resolve().parents[1]


class RetrievalTests(unittest.TestCase):
    def test_python_operators_survive_tokenization(self):
        self.assertTrue({":=", "~=", "except*", "|"} <= set(R.tokens(":= ~= except* int | None")))

    def test_bm25_does_not_build_dense_indexes(self):
        chunks = [
            {"doc": "pep-a", "section": "A", "text": "The := operator is called walrus.",
             "index_text": "The := operator is called walrus."},
            {"doc": "pep-b", "section": "B", "text": "The operator has other uses.",
             "index_text": "The operator has other uses."},
        ]
        ret = R.Retriever(chunks, "bm25")
        self.assertIsNone(ret.vec)
        self.assertEqual(ret.search(":=", 1)[0]["doc"], "pep-a")

    def test_invalid_method_fails_explicitly(self):
        with self.assertRaises(ValueError):
            R.Retriever([{"index_text": "sample text"}], "bm26")

    def test_answer_preserves_full_numbered_import_order(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        question = "In what order should groups of imports appear at the top of a module?"
        answer = R.answer_extractive(question, ret.search(question), ret)
        self.assertEqual(
            answer,
            "Imports should be grouped in the following order: "
            "1. Standard library imports. "
            "2. Related third party imports. "
            "3. Local application/library specific imports.",
        )

    def test_answer_gives_complete_multi_string_parameter_annotation(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        question = "How do I say that a parameter only accepts a few specific values such as particular strings?"
        answer = R.answer_extractive(question, ret.search(question), ret)
        self.assertIn('mode: Literal["r", "w", "a", "x", "r+", "w+", "a+", "x+"]', answer)
        self.assertNotIn("Literal[4]", answer)

    def test_first_support_release_abstains_without_attributed_version(self):
        records = [json.loads(line) for line in (ROOT / "eval/fresh_questions.jsonl").read_text().splitlines()]
        question = next(record["question"] for record in records if record["id"] == "fu01")
        ret = R.Retriever(R.load_chunks(), "bm25")
        hits = ret.search(question)
        self.assertEqual(len(hits), 5)
        self.assertTrue(any("pip 19.0" in hit["text"] and "in-tree backends" in hit["text"]
                            for hit in hits))
        self.assertEqual(R.answer_extractive(question, hits, ret), R.ABSTAIN)

    def test_first_support_release_uses_explicit_tool_feature_attribution(self):
        chunks = []
        for passage in (
            "Atlas 1.2 first supported remote plugin loading.",
            "Orion 9.0 first supported local plugin loading.",
            "Atlas 2.4 first supported local plugin loading.",
        ):
            chunks.append({"doc": "release-notes", "section": "Releases", "text": passage,
                           "index_text": passage})
        ret = R.Retriever(chunks, "bm25")
        question = "Which Atlas release first supported local plugin loading?"
        self.assertEqual(R.answer_extractive(question, ret.search(question), ret), "Atlas 2.4")

    def test_first_implemented_release_abstains_without_attributed_version(self):
        records = [json.loads(line) for line in (ROOT / "eval/fresh_questions.jsonl").read_text().splitlines()]
        question = next(record["question"] for record in records if record["id"] == "fu04")
        ret = R.Retriever(R.load_chunks(), "bm25")
        hits = ret.search(question)
        self.assertEqual(len(hits), 5)
        self.assertTrue(any("P.args" in hit["text"] and "P.kwargs" in hit["text"] for hit in hits))
        self.assertEqual(R.answer_extractive(question, hits, ret), R.ABSTAIN)

    def test_first_implemented_release_uses_same_verb_tool_and_feature(self):
        chunks = []
        for passage in (
            "Atlas 1.2 first supported P.args and P.kwargs from PEP 612.",
            "Orion 9.0 first implemented P.args and P.kwargs from PEP 612.",
            "Atlas 1.4 first implemented P.args and P.kwargs from PEP 612.",
        ):
            chunks.append({"doc": "release-notes", "section": "Releases", "text": passage,
                           "index_text": passage})
        ret = R.Retriever(chunks, "bm25")
        question = "Which Atlas release first implemented P.args and P.kwargs from PEP 612?"
        self.assertEqual(R.answer_extractive(question, ret.search(question), ret), "Atlas 1.4")

    def test_first_published_project_abstains_without_attributed_project(self):
        records = [json.loads(line) for line in (ROOT / "eval/fresh_questions.jsonl").read_text().splitlines()]
        question = next(record["question"] for record in records if record["id"] == "fu03")
        ret = R.Retriever(R.load_chunks(), "bm25")
        hits = ret.search(question)
        self.assertEqual(len(hits), 5)
        self.assertIn("MyObject", hits[0]["text"])
        self.assertTrue(any("pypi.python.org" in hit["text"] for hit in hits))
        self.assertEqual(R.answer_extractive(question, hits, ret), R.ABSTAIN)

    def test_first_published_project_requires_explicit_claim(self):
        passages = (
            "Orion is a PackageHub project with an API annotated with TaggedValue.",
            "Atlas was the first PackageHub project to publish an API annotated with TaggedValue.",
        )
        chunks = [{"doc": "release-notes", "section": "Projects", "text": passage,
                   "index_text": passage} for passage in passages]
        ret = R.Retriever(chunks, "bm25")
        question = "Which PackageHub project first published an API annotated with TaggedValue?"
        self.assertEqual(R.answer_extractive(question, ret.search(question), ret), "Atlas")

    def test_answer_explains_decorator_marker_and_influences(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        question = "Which character was chosen to introduce a decorator, and what other languages' usage influenced it?"
        answer = R.answer_extractive(question, ret.search(question), ret)
        for detail in ("@", "Javadoc", "Java 1.5", "annotations"):
            with self.subTest(detail=detail):
                self.assertIn(detail, answer)

    def test_answer_preserves_all_annotated_forms(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        question = "How is a pre-release such as a release candidate spelled in a version number?"
        self.assertEqual(R.answer_extractive(question, ret.search(question), ret),
                         "alpha: aN; beta: bN; release candidate: rcN")
        partial = dict(ret.search(question)[0])
        partial["text"] = (
            'Some projects use an "alpha, beta, release candidate" pre-release cycle. '
            'These pre-releases are indicated in the version identifier:: '
            'X.YaN # Alpha release X.YbN # Beta release'
        )
        partial["index_text"] = partial["text"]
        self.assertEqual(R.answer_extractive(question, [partial], ret), R.ABSTAIN)

    def test_answer_selects_stated_numeric_bound(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        question = "What is the longest a line of code should be in the standard style?"
        self.assertEqual(R.answer_extractive(question, ret.search(question), ret),
                         "Limit all lines to a maximum of 79 characters.")
        code_question = "What is the maximum length of a code line?"
        self.assertEqual(R.answer_extractive(code_question, ret.search(code_question), ret),
                         "Limit all lines to a maximum of 79 characters.")
        docstring_question = "What is the maximum length of a docstring line?"
        self.assertEqual(
            R.answer_extractive(docstring_question, ret.search(docstring_question), ret),
            "For flowing long blocks of text with fewer structural restrictions "
            "(docstrings or comments), the line length should be limited to 72 characters.",
        )
        comment_question = "What is the maximum length of a comment line?"
        self.assertEqual(R.answer_extractive(comment_question, ret.search(comment_question), ret),
                         "For flowing long blocks of text with fewer structural restrictions "
                         "(docstrings or comments), the line length should be limited to 72 characters.")
        missing_topic = "What is the maximum recursion depth allowed by default?"
        self.assertEqual(R.answer_extractive(missing_topic, ret.search(missing_topic), ret), R.ABSTAIN)

    def test_default_numeric_bound_abstains_without_a_stated_limit(self):
        records = [json.loads(line) for line in (ROOT / "eval/fresh_questions.jsonl").read_text().splitlines()]
        question = next(record["question"] for record in records if record["id"] == "fu05")
        ret = R.Retriever(R.load_chunks(), "bm25")
        hits = ret.search(question)
        self.assertEqual(len(hits), 5)
        self.assertTrue(all(hit["doc"] == "pep-0654" for hit in hits))
        self.assertTrue(any("traceback.print_exception" in hit["text"] for hit in hits))
        self.assertEqual(R.answer_extractive(question, hits, ret), R.ABSTAIN)

    def test_default_numeric_bound_accepts_explicit_frame_count(self):
        passage = "CPython displays a default maximum of 12 traceback frames for an ExceptionGroup."
        chunk = {"doc": "spec", "section": "ExceptionGroup traceback limits",
                 "text": passage, "index_text": passage}
        ret = R.Retriever([chunk], "bm25")
        question = "What is the default maximum number of traceback frames displayed for an ExceptionGroup in CPython?"
        self.assertEqual(R.answer_extractive(question, ret.search(question), ret), passage)

    def test_answer_explains_rejected_default_and_factory_remedy(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        question = "What happens if I give a dataclass field a list as its default value?"
        answer = R.answer_extractive(question, ret.search(question), ret)
        self.assertIn("PEP 557", answer)
        self.assertRegex(answer, r"raise.*TypeError")
        self.assertIn("list", answer)
        self.assertIn("field(default_factory=list)", answer)
        self.assertNotIn("ValueError", answer)
        self.assertNotIn("no other way to give the field an initial value", answer)
        dict_question = "What happens if I give a dataclass field a dict as its default value?"
        dict_answer = R.answer_extractive(dict_question, ret.search(dict_question), ret)
        self.assertIn("PEP 557", dict_answer)
        self.assertRegex(dict_answer, r"raise.*TypeError.*dict")
        self.assertNotIn("field(default_factory=list)", dict_answer)
        self.assertNotIn("field(default_factory=", dict_answer)

    def test_answer_selects_saying_that_contrasts_both_named_terms(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        question = "Which saying in Python's guiding aphorisms contrasts explicit with implicit?"
        answer = R.answer_extractive(question, ret.search(question), ret)
        self.assertEqual(answer, "Explicit is better than implicit.")
        missing_topic = "Which quantum saying contrasts explicit with implicit?"
        self.assertEqual(R.answer_extractive(missing_topic, ret.search(missing_topic), ret), R.ABSTAIN)

    def test_answer_selects_unique_saying_about_frozen_topic(self):
        records = [json.loads(line) for line in (ROOT / "eval/fresh_questions.jsonl").read_text().splitlines()]
        question = next(record["question"] for record in records if record["id"] == "f02")
        ret = R.Retriever(R.load_chunks(), "bm25")
        hits = ret.search(question)
        self.assertEqual(len(hits), 5)
        self.assertEqual(R.answer_extractive(question, hits, ret),
                         "In the face of ambiguity, refuse the temptation to guess.")

    def test_answer_defines_frozen_dotted_attribute(self):
        records = [json.loads(line) for line in (ROOT / "eval/fresh_questions.jsonl").read_text().splitlines()]
        question = next(record["question"] for record in records if record["id"] == "f05")
        ret = R.Retriever(R.load_chunks(), "bm25")
        hits = ret.search(question)
        self.assertEqual(len(hits), 5)
        self.assertEqual(hits[0]["doc"], "pep-0380")
        self.assertFalse(any("or None if there are no arguments" in hit["text"] for hit in hits))
        answer = R.answer_extractive(question, hits, ret)
        self.assertIn("``StopIteration`` exception", answer)
        self.assertIn("``value`` attribute", answer)
        self.assertIn("holds its first argument, or None if there are no arguments", answer)
        self.assertNotIn("yield from", answer)

    def test_bare_annotation_does_not_initialize_frozen_variable(self):
        records = [json.loads(line) for line in (ROOT / "eval/fresh_questions.jsonl").read_text().splitlines()]
        question = next(record["question"] for record in records if record["id"] == "f11")
        ret = R.Retriever(R.load_chunks(), "bm25")
        hits = ret.search(question)
        self.assertEqual(len(hits), 5)
        self.assertFalse(any("uninitialized" in hit["text"] for hit in hits))
        answer = R.answer_extractive(question, hits, ret)
        self.assertTrue(answer.startswith("No."), answer)
        self.assertIn("uninitialized", answer)
        self.assertIn("NameError", answer)
        self.assertNotIn("It was proposed", answer)

    def test_module_satisfies_frozen_protocol_when_interface_matches(self):
        records = [json.loads(line) for line in (ROOT / "eval/fresh_questions.jsonl").read_text().splitlines()]
        question = next(record["question"] for record in records if record["id"] == "f12")
        ret = R.Retriever(R.load_chunks(), "bm25")
        hits = ret.search(question)
        self.assertEqual(len(hits), 5)
        answer = R.answer_extractive(question, hits, ret)
        self.assertTrue(answer.startswith("Yes."), answer)
        for term in ("public interface", "compatible", "protocol"):
            self.assertIn(term, answer)
        self.assertNotIn("runtime implementation", answer)

    def test_frozen_assignment_uses_its_own_exception(self):
        records = [json.loads(line) for line in (ROOT / "eval/fresh_questions.jsonl").read_text().splitlines()]
        question = next(record["question"] for record in records if record["id"] == "f13")
        ret = R.Retriever(R.load_chunks(), "bm25")
        hits = ret.search(question)
        self.assertEqual(len(hits), 5)
        self.assertIn("FrozenInstanceError", hits[0]["text"])
        self.assertIn("ValueError", hits[1]["text"])
        answer = R.answer_extractive(question, hits, ret)
        self.assertEqual(answer, "FrozenInstanceError")
        self.assertNotIn("ValueError", answer)

    def test_precedence_answer_preserves_both_comparisons(self):
        records = [json.loads(line) for line in (ROOT / "eval/fresh_questions.jsonl").read_text().splitlines()]
        question = next(record["question"] for record in records if record["id"] == "f14")
        ret = R.Retriever(R.load_chunks(), "bm25")
        hits = ret.search(question)
        self.assertEqual(len(hits), 5)
        answer = R.answer_extractive(question, hits, ret)
        self.assertIn("more tightly than a comma", answer)
        self.assertIn("less tightly than all other operators", answer)

    def test_every_named_pattern_branch_binds_same_names(self):
        records = [json.loads(line) for line in (ROOT / "eval/fresh_questions.jsonl").read_text().splitlines()]
        question = next(record["question"] for record in records if record["id"] == "f19")
        ret = R.Retriever(R.load_chunks(), "bm25")
        hits = ret.search(question)
        self.assertEqual(len(hits), 5)
        self.assertFalse(any("Each subpattern must bind the same set of names." in hit["text"] for hit in hits))
        answer = R.answer_extractive(question, hits, ret)
        self.assertEqual(answer, "Each subpattern must bind the same set of names.")
        self.assertNotIn("a given name may be bound only once", answer)

    def test_unmatched_group_remainder_propagates_after_clauses(self):
        records = [json.loads(line) for line in (ROOT / "eval/fresh_questions.jsonl").read_text().splitlines()]
        question = next(record["question"] for record in records if record["id"] == "f20")
        ret = R.Retriever(R.load_chunks(), "bm25")
        hits = ret.search(question)
        self.assertEqual(len(hits), 5)
        self.assertFalse(any("remaining part of the group is propagated on" in hit["text"] for hit in hits))
        answer = R.answer_extractive(question, hits, ret)
        self.assertIn("remaining part of the group", answer)
        self.assertIn("propagated on", answer)
        self.assertNotIn("matched by following", answer)

    def test_answer_names_expression_and_explains_delegation(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        question = "What new expression lets a generator hand off part of its work to another generator?"
        answer = R.answer_extractive(question, ret.search(question), ret)
        self.assertIn("yield from <expr>", answer)
        self.assertIn("iterator is run to exhaustion", answer)
        self.assertIn("delegating generator", answer)

    def test_answer_selects_file_by_its_role(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        virtual_env = "What is the name of the file that marks a directory as a virtual environment?"
        self.assertEqual(R.answer_extractive(virtual_env, ret.search(virtual_env), ret), "pyvenv.cfg")
        standard_library = "What is the name of the marker file used to find the standard library?"
        self.assertEqual(R.answer_extractive(standard_library, ret.search(standard_library), ret), "os.py")
        build_requirements = "What is the name of the file where a project declares its build requirements?"
        self.assertEqual(R.answer_extractive(build_requirements, ret.search(build_requirements), ret),
                         "pyproject.toml")

    def test_answer_identifies_build_system_dependency_key(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        question = (
            "What is the key that lists build system "
            "dependencies in pyproject.toml?"
        )

        hits = ret.search(question)
        answer = R.answer_extractive(question, hits, ret)

        self.assertEqual(hits[0]["doc"], "pep-0518")
        self.assertRegex(answer, r"\brequires\b")

    def test_configuration_key_uses_its_documented_purpose(self):
        passages = (
            "The cache timeout in service.ini controls how long records stay warm. "
            "This configuration guide also discusses the cache timeout setting.",
            "In service.ini, the ``expiry_window`` key stores the cache timeout in seconds.",
            "In service.ini, the ``log_level`` key controls diagnostic logging detail.",
        )
        chunks = [{"doc": "guide", "section": "Settings", "text": passage,
                   "index_text": passage} for passage in passages]
        ret = R.Retriever(chunks, "bm25")
        question = "Which configuration key stores the cache timeout in service.ini?"
        self.assertEqual(R.answer_extractive(question, chunks, ret), "expiry_window")

    def test_configuration_key_links_following_purpose_statement(self):
        passage = ("One field is defined for the queue: ``retry_limit``. "
                   "This field sets the number of failed attempts before a job is abandoned.")
        chunk = {"doc": "guide", "section": "Queue", "text": passage, "index_text": passage}
        ret = R.Retriever([chunk], "bm25")
        question = "What is the field that sets the number of failed attempts?"
        self.assertEqual(R.answer_extractive(question, [chunk], ret), "retry_limit")

    def test_configuration_key_abstains_without_purpose_attribution(self):
        passages = (
            "In service.ini, the cache timeout affects record expiry; "
            "the ``log_level`` key controls diagnostic logging detail.",
            "The service.ini guide describes cache timeout behavior but names no setting for it.",
            "In service.ini, the ``debug_mode`` key does not store the cache timeout.",
            "In service.ini, the ``log_level`` key controls logging; "
            "the cache timeout is configured elsewhere.",
            "In service.ini, the ``log_level`` key controls logging, "
            "while the cache timeout uses a separate setting.",
            "In service.ini, the ``log_level`` key controls logging, "
            "and the cache timeout uses a separate setting.",
            "In service.ini, the ``log_level`` key controls logging. "
            "This key sets logging detail; the cache timeout is configured elsewhere.",
        )
        chunks = [{"doc": "guide", "section": "Settings", "text": passage,
                   "index_text": passage} for passage in passages]
        ret = R.Retriever(chunks, "bm25")
        question = "Which configuration key stores the cache timeout in service.ini?"
        self.assertEqual(R.answer_extractive(question, chunks, ret), R.ABSTAIN)

    def test_configuration_key_selector_ignores_questions_about_key_behavior(self):
        question = "What does each key in feature-options name?"
        self.assertIsNone(R.configuration_key_answer(question, []))

    def test_answer_selects_method_by_role(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        after_constructor = "Which method can you define to run extra initialisation after the generated constructor?"
        self.assertEqual(R.answer_extractive(after_constructor, ret.search(after_constructor), ret),
                         "__post_init__()")
        generated_constructor = "Which method is generated as the dataclass constructor?"
        self.assertEqual(R.answer_extractive(generated_constructor, ret.search(generated_constructor), ret),
                         "__init__()")

    def test_answer_selects_hook_by_role(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        wheel = "Which hook must a build backend implement to produce a wheel?"
        self.assertEqual(R.answer_extractive(wheel, ret.search(wheel), ret), "build_wheel")
        metadata = "Which optional hook lets a backend prepare wheel metadata without building a wheel?"
        self.assertEqual(R.answer_extractive(metadata, ret.search(metadata), ret),
                         "prepare_metadata_for_build_wheel")
        sdist = "Which hook must a build backend implement to produce an sdist?"
        self.assertEqual(R.answer_extractive(sdist, ret.search(sdist), ret), "build_sdist")

    def test_answer_uses_decorator_named_in_section_heading(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        question = "What decorator makes a protocol class usable with isinstance?"
        answer = R.answer_extractive(question, ret.search(question), ret)
        self.assertEqual(answer, "@runtime_checkable")

    def test_answer_preserves_short_aphorism(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        question = "What does the Zen of Python say about readability?"
        self.assertEqual(R.answer_extractive(question, ret.search(question), ret), "Readability counts.")

    def test_answer_selects_local_version_separator(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        question = "What character separates a local version label from the public version identifier?"
        answer = R.answer_extractive(question, ret.search(question), ret)
        self.assertIn("separated from the public version identifier by a plus", answer)

    def test_answer_abstains_when_topic_is_missing(self):
        ret = R.Retriever(R.load_chunks(), "bm25")
        for question in (
            "How many generations does Python's cyclic garbage collector use by default?",
            "Which release removed the global interpreter lock by default?",
            "Which Python release first included the tomllib module?",
        ):
            with self.subTest(question=question):
                self.assertEqual(R.answer_extractive(question, ret.search(question), ret), R.ABSTAIN)


class EvaluationDataTests(unittest.TestCase):
    def test_heldout_references_have_evidence_in_gold_document(self):
        records = [json.loads(line) for line in (ROOT / "eval/heldout.jsonl").read_text().splitlines()]
        self.assertEqual(len(records), len({q["id"] for q in records}))
        for q in records:
            self.assertTrue(q["reference_answer"])
            if q["doc"]:
                doc = (ROOT / "data" / f"{q['doc']}.rst").read_text().lower()
                self.assertRegex(" ".join(doc.split()), q["evidence"])
                self.assertIn(" ".join(q["support_quote"].lower().split()), " ".join(doc.split()))
            else:
                self.assertEqual(q["reference_answer"], R.ABSTAIN)


class JudgeTests(unittest.TestCase):
    def test_lexical_judge_distinguishes_negated_valve_claims(self):
        opens = "The silver valve opens when pressure rises."
        does_not_open = "The silver valve does not open when pressure rises."
        for context, claim, expected in (
            (opens, opens, True),
            (opens, does_not_open, False),
            (does_not_open, opens, False),
            (does_not_open, does_not_open, True),
            (opens + " The red light does not blink.", opens, True),
        ):
            with self.subTest(context=context, claim=claim):
                self.assertEqual(R.supported_lexical(claim, context), expected)

    def test_llm_judge_requires_exact_verdict(self):
        with patch.object(R, "llm", return_value="SUPPORTED"):
            self.assertTrue(R.supported_llm("claim", "context"))
        with patch.object(R, "llm", return_value="UNSUPPORTED"):
            self.assertFalse(R.supported_llm("claim", "context"))
        with patch.object(R, "llm", return_value="SUPPORTED because it appears likely"):
            with self.assertRaises(ValueError):
                R.supported_llm("claim", "context")


if __name__ == "__main__":
    unittest.main()
