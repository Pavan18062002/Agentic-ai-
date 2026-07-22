import unittest

from src.assignment_pipeline import run_assignment_pipeline


class AssignmentPipelineTests(unittest.TestCase):
    def test_out_of_scope_query_returns_insufficient_information(self):
        result = run_assignment_pipeline("What are the current interest rates set by the Federal Reserve?")
        self.assertIn("Insufficient information", result["generation"])

    def test_in_scope_query_returns_grounded_answer(self):
        result = run_assignment_pipeline("What is trunk-based development and why do teams adopt it?")
        texto = result["generation"].lower()
        self.assertIn("trunk-based", texto)
        self.assertIn("sources:", texto)


if __name__ == "__main__":
    unittest.main()
