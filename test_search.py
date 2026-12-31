import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from hosted import main


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)
        self.record = patch.object(main, "record").start()
        self.addCleanup(patch.stopall)

    def search(self, pages, query="needle"):
        return self.client.post("/api/search", json={"pages": pages, "query": query})

    def test_page_attribution_and_isolation(self):
        self.assertEqual(self.search(["first", "needle"]).json()[0]["page"], 2)
        self.assertEqual(self.search(["second"]).json(), [])
        self.record.assert_called_with()

    def test_overlap(self):
        hits = self.search(["a " * 335 + "needle"]).json()
        self.assertEqual({h["passage"] for h in hits}, {1, 2})

    def test_document_limits(self):
        self.assertEqual(self.search(["needle"] * 150).status_code, 200)
        invalid = self.search(["needle"] * 151)
        self.assertEqual(invalid.status_code, 422)
        self.assertNotIn("needle", invalid.text)
        self.assertEqual(self.search(["x " * 250000]).status_code, 200)
        self.assertEqual(self.search(["x" * 500001]).status_code, 413)

    def test_empty(self):
        self.assertEqual(self.search(["  "]).status_code, 422)
        self.assertEqual(self.search(["needle"], "???").json(), [])
        self.record.assert_not_called()

    def test_counter_outage(self):
        self.record.side_effect = main.psycopg.OperationalError("confidential")
        response = self.search(["needle"])
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("confidential", response.text)
        self.assertIn("counter", response.text)

    def test_explicit_provider(self):
        import importlib.util
        from pathlib import Path
        spec = importlib.util.spec_from_file_location("config", Path(__file__).parent / "core/config.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        private = module.Settings(allow_external_content=False, ollama_base_url="http://localhost:11434")
        private.require_consent("ollama")
        with self.assertRaises(ValueError):
            private.require_consent("gemini")
        with self.assertRaises(ValueError):
            module.Settings(allow_external_content=False, ollama_base_url="https://other.example").require_consent("ollama")
        module.Settings(allow_external_content=True).require_consent("gemini")
