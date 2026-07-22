import unittest
from unittest.mock import patch

from agent.executor import executor_node
from agent.reviewer import _call_openai_with_retry


class ExecutorOutputTests(unittest.TestCase):
    def test_executor_node_stores_string_execution_log(self):
        fake_result = {
            "technical_approach": "Use a small service for the workflow.",
            "dependencies": "None",
            "effort_estimate": "small",
        }

        with patch("agent.executor._execute_step_with_retry", return_value=fake_result):
            state = {
                "request": "Add a feature",
                "plan": [{
                    "step_name": "Implement",
                    "description": "",
                    "expected_output": "",
                    "acceptance_criteria": "",
                }],
                "current_step_idx": 0,
                "execution_log": [],
                "review": {},
            }

            result = executor_node(state)

        self.assertIsInstance(result["execution_log"], list)
        self.assertEqual(len(result["execution_log"]), 1)
        entry = result["execution_log"][0]
        self.assertIsInstance(entry, str)
        self.assertTrue(entry.startswith("Step 1/1:"))
        self.assertIn("Use a small service for the workflow.", entry)
        self.assertEqual(result["current_step_idx"], 1)

    def test_reviewer_handles_string_execution_log_entries(self):
        class FakeLLM:
            def invoke(self, messages):
                class FakeResponse:
                    content = '{"coverage_score": 5, "gaps": [], "recommendation": "Approved for development"}'
                return FakeResponse()

        with patch("agent.reviewer.ChatOpenAI", return_value=FakeLLM()):
            review = _call_openai_with_retry(
                request="Add a feature",
                execution_log=["Step 1/1: Implement | Technical Approach: Build it | Dependencies: None | Effort Estimate: SMALL"],
            )

        self.assertEqual(review["coverage_score"], 5)
        self.assertEqual(review["gaps"], [])
        self.assertEqual(review["recommendation"], "Approved for development")


if __name__ == "__main__":
    unittest.main()
