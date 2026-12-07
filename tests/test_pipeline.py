import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from answers import answer, validate_quotes
from evaluate import evaluate
from retrieval import Index, load_passages
from server import ROOT


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.index = Index(load_passages(ROOT / "corpus"))

    def test_citations_preserve_original_line_numbers(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "sample.md"
            path.write_text("# Sample\n\nFirst source line.\nSecond source line.\n", encoding="utf-8")
            passage, = load_passages(path.parent)
        self.assertEqual((passage.first_line, passage.last_line), (3, 4))
        self.assertEqual(passage.text, "First source line. Second source line.")

    def test_hybrid_recovers_misspelled_query(self):
        question = "How long does expres shiping take?"
        self.assertNotIn("orders:3", [p.id for p in self.index.search(question, "bm25")])
        result = answer(self.index, question)
        self.assertEqual(result["evidence"][0]["source"], "orders:3")
        self.assertIn("2 business days", result["evidence"][0]["quote"])

    def test_tangential_match_still_abstains(self):
        result = answer(self.index, "What is the price of a subscription?")
        self.assertTrue(result["passages"])
        self.assertTrue(result["abstained"])

    def test_quote_validator_rejects_invented_text_and_unknown_sources(self):
        hits = self.index.search("express shipping")
        source = hits[0]
        self.assertEqual(validate_quotes([{"source": source.id, "quote": source.text}], hits),
                         [{"source": source.id, "quote": source.text}])
        for item in ({"source": source.id, "quote": "Express shipping is free."},
                     {"source": "unknown:1", "quote": source.text}):
            with self.subTest(item=item), self.assertRaises(ValueError):
                validate_quotes([item], hits)

    def test_model_failure_falls_back(self):
        with patch("answers.select_with_model", side_effect=OSError("unavailable")):
            result = answer(self.index, "How long does express shipping take?", model="local")
        self.assertEqual(result["mode"], "extractive")
        self.assertTrue(result["notice"])
        self.assertTrue(result["evidence"])

    def test_demo_benchmark_quality_floor(self):
        cases = json.loads((ROOT / "benchmark.json").read_text(encoding="utf-8"))
        metrics = evaluate(self.index, cases, "hybrid")
        self.assertGreaterEqual(metrics["recall_at_3"], 0.9)
        self.assertGreaterEqual(metrics["evidence_match"], 0.9)
        self.assertEqual(metrics["unsupported_abstention"], 1)
