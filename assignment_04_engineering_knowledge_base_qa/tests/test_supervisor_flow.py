import unittest

from src.supervisor import run_supervisor
from src.mcp_server import FastMCPServer


class SupervisorFlowTests(unittest.TestCase):
    def test_supervisor_routes_to_workers_and_finishes(self):
        server = FastMCPServer()
        result = run_supervisor("What is FAISS used for?", server, max_iterations=5)

        self.assertTrue(result["completed"])
        self.assertIn("answer", result)
        self.assertTrue(any(step["worker"] == "retrieval_worker" for step in result["trace"]))
        self.assertTrue(any(step["worker"] == "relevance_worker" for step in result["trace"]))
        self.assertTrue(any(step["worker"] == "generation_worker" for step in result["trace"]))


if __name__ == "__main__":
    unittest.main()
