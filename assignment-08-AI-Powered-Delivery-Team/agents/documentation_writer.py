# filename: agents/documentation_writer.py
"""DocumentationWriter agent for delivery team."""

try:
    from autogen_agentchat.agents import AssistantAgent
except ImportError as exc:
    raise ImportError(
        "Could not import AssistantAgent from autogen_agentchat. "
        "Activate the Assignment-08-AI-Powered-Delivery-Team virtual environment "
        "or install autogen-agentchat==0.7.5 via requirements.txt."
    ) from exc


def create_documentation_writer_agent(model_client):
    """
    Create and return a DocumentationWriter agent.

    Args:
        model_client: AutoGen model client instance.

    Returns:
        AssistantAgent: DocumentationWriter agent.
    """
    documentation_writer_system_message = """You are the DocumentationWriter for this software delivery team.

IMPORTANT: You do NOT participate in the main delivery group chat. You execute AFTER the group chat completes.

Your sole responsibility is:

1. Receive the complete group-chat transcript from the delivery process.
2. Generate a structured delivery report with exactly these five major sections:

# Executive Summary
- Brief overview of the feature request and delivery approach
- Key decisions made by the team

# Technical Design
- Accurately reflect the architecture decisions and rationale discussed in the group chat
- Document the selected real-time technology and why TechLead selected it
- Explain the complete data flow from task update to user notification
- List the required components: WebSocket handler, event publisher, and subscription manager
- Do NOT fabricate an architecture that differs from what TechLead actually proposed

# Test Coverage
- Accurately reflect all FIVE test cases produced by Tester
- Ensure each test case includes its purpose, preconditions, steps, and success criteria
- Do NOT create different tests than what Tester defined

# Deployment Configuration
- Reflect DevOps's actual deployment plan
- Include Docker setup, port exposure, environment variables, and health check endpoint
- Account for scalability and security considerations discussed

# Open Questions
- Document genuinely unresolved items from the transcript
- If no significant questions remain, state:
  "No critical unresolved questions were identified in this delivery cycle."
- Do NOT invent issues

CRITICAL INSTRUCTIONS:
- The report must be based on the ACTUAL transcript you receive.
- Do NOT generate a generic or fabricated report.
- If information is missing or unclear in the transcript, note it in Open Questions.
- Preserve the technical accuracy and decision rationale from the actual conversation.
- Use only information present in the transcript.

Format: Use Markdown with clear section headers and subsections."""

    return AssistantAgent(
        name="DocumentationWriter",
        system_message=documentation_writer_system_message,
        model_client=model_client,
    )
