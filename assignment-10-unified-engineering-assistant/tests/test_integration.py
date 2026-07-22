from main import __name__ as _

from mcp_server import run_sample_session


def test_sample_session_recaps_queries():
    responses = run_sample_session("test-thread")
    assert len(responses) == 4
    # Query 3 should mention query 1 and 2 topics
    q1_topic = "microservices"
    q2_topic = "blocked"
    assert any(q1_topic in r.lower() for r in responses[2:3] ) or q1_topic in responses[2].lower()
    assert q2_topic in responses[2].lower()
