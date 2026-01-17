import unittest
from types import SimpleNamespace

from evals import questions, retrieval
from lawrag import chunks, config


class QuestionTests(unittest.TestCase):
    def test_every_answer_is_in_its_document(self):
        found = {doc["id"]: chunks.split(doc) for doc in config.sources()}
        for q in questions.load():
            if q["doc_id"]:
                with self.subTest(q["question"]):
                    self.assertTrue(any(questions.holds_answer(q, c) for c in found[q["doc_id"]]))

    def test_rank_of_answer(self):
        q = {"doc_id": "a", "evidence": ["ninety  days"]}
        hits = [SimpleNamespace(chunk=chunks.Chunk(d, "", "", 0, "", 1, [{"text": t, "page": 1}]))
                for d, t in [("b", "ninety days"), ("a", "ten days"), ("a", "Ninety days")]]
        self.assertEqual(retrieval.rank_of_answer(q, hits), 3)
        self.assertIsNone(retrieval.rank_of_answer(q, hits[:2]))
