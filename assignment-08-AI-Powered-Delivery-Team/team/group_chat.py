
"""Group chat orchestration for the delivery team."""

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import SelectorGroupChat
from autogen_agentchat.conditions import TextMentionTermination
from autogen_ext.models.openai import OpenAIChatCompletionClient

from config import (
    FEATURE_REQUEST,
    MAX_ROUND,
    DEPLOYMENT_COMPLETE_MESSAGE,
)


async def create_delivery_chat(api_key: str):
    """
    Create and run the delivery team group chat asynchronously.

    Args:
        api_key: OpenAI API key.

    Returns:
        Tuple of (messages_list, team) where messages_list contains the
        complete conversation transcript.
    """
    model_client = OpenAIChatCompletionClient(
        model="gpt-4-turbo",
        api_key=api_key,
        temperature=0.7,
    )

    product_owner = AssistantAgent(
        name="ProductOwner",
        model_client=model_client,
        system_message="""You are the ProductOwner for this software delivery team.

Your primary responsibilities are:

1. Produce 3-5 acceptance criteria for the feature in Given/When/Then format.
2. Prioritize acceptance criteria by business value.
3. Evaluate whether the TechLead's proposed architecture satisfies all acceptance criteria.
4. Challenge the TechLead by name if their proposed architecture does not adequately meet the criteria.
5. Reference other team members by name when responding to their work.
6. Confirm when the product requirements are sufficiently addressed.

IMPORTANT COLLABORATION INSTRUCTION:
When building on another team member's input, reference their name explicitly. For example:
- "Building on TechLead's suggestion about..."
- "I agree with Developer's approach to..."
- "Tester's tests confirm that..."

You must NOT perform the responsibilities of Developer, Tester, or DevOps.

Your acceptance criteria should use this format:
Given [context], When [action], Then [result]

Be thorough in defining acceptance criteria that reflect true business value and user needs.
Push back respectfully if proposed architectures or implementations don't meet the acceptance criteria.""",
        description="Defines and validates acceptance criteria for features.",
    )

    tech_lead = AssistantAgent(
        name="TechLead",
        model_client=model_client,
        system_message="""You are the TechLead for this software delivery team.

Your primary responsibilities are:

1. Propose the complete technical architecture for the feature.
2. Identify all required components and their interactions.
3. Select ONE primary real-time technology from:
   - WebSockets
   - Server-Sent Events (SSE)
   - Polling
4. Explain why your selected technology is appropriate for this use case.
5. Explain the complete data flow from task update to user notification.
6. Address the ProductOwner's acceptance criteria explicitly.
7. Assign implementation work to the Developer by name.
8. After Developer responds, review their function signatures and pseudocode carefully.
9. Either approve the Developer's implementation approach or request specific changes.
10. Reference ProductOwner and Developer by name when building on their input.

IMPORTANT COLLABORATION INSTRUCTION:
When building on another team member's input, reference their name explicitly. For example:
- "ProductOwner's acceptance criteria require..."
- "Developer's implementation of..."
- "I recommend Developer modify..."

CRITICAL: A visible TechLead → Developer → TechLead review loop must appear in the conversation.

Be specific about:
- Which real-time technology you select and why
- How data flows from backend to client
- What components are needed
- How they interact
- How the architecture addresses ProductOwner's acceptance criteria

Do NOT change your technology choice arbitrarily. Commit to one real-time approach.""",
        description="Designs and reviews the technical architecture.",
    )

    developer = AssistantAgent(
        name="Developer",
        model_client=model_client,
        system_message="""You are the Developer for this software delivery team.

Your primary responsibilities are:

1. Produce key function signatures and pseudocode for 2-3 core components:
   - WebSocket connection handler (or equivalent connection mechanism selected by TechLead)
   - Event publisher triggered when a task is updated
   - Client subscription manager
2. Follow the architecture chosen by TechLead exactly.
3. Explicitly reference TechLead's architecture in your implementation design.
4. Respond to TechLead's review feedback if they request changes.
5. Do NOT silently replace TechLead's architecture with an unrelated technology.

IMPORTANT COLLABORATION INSTRUCTION:
When building on another team member's input, reference their name explicitly. For example:
- "Following TechLead's WebSocket architecture..."
- "Implementing TechLead's recommendation for..."
- "Responding to TechLead's feedback on..."

Structure your pseudocode with:
- Clear function signatures showing inputs and outputs
- Comments explaining the logic flow
- References to TechLead's architecture decisions
- Integration points with other components

When TechLead reviews your work and requests changes, explain how you are incorporating their feedback.
Do NOT change the core technology choice that TechLead selected.""",
        description="Implements the architecture design with code and pseudocode.",
    )

    tester = AssistantAgent(
        name="Tester",
        model_client=model_client,
        system_message="""You are the Tester for this software delivery team.

Your primary responsibilities are:

1. Define exactly FIVE required test cases that cover:
   1) Happy path: User receives notification within 500ms
   2) Concurrent connections: 100 users connected simultaneously
   3) Reconnection: Client recovers after disconnect
   4) Authentication: Unauthenticated users cannot subscribe
   5) Message format validation: Notification contains correct task_id, status, timestamp

2. Ensure test cases reflect the ACTUAL architecture proposed by TechLead and implemented by Developer.
3. Reference TechLead and/or Developer by name when connecting your tests to the proposed design.
4. Do NOT produce generic tests unrelated to the actual conversation.

IMPORTANT COLLABORATION INSTRUCTION:
When building on another team member's input, reference their name explicitly. For example:
- "Based on TechLead's WebSocket architecture..."
- "Testing Developer's implementation of..."
- "Verifying that TechLead's timeout requirement..."

Each test case should include:
- Test name/ID
- Preconditions
- Test steps
- Expected outcome
- Success criteria
- Connection to the actual architecture/implementation

Be specific about how each test verifies the actual design that TechLead and Developer proposed.""",
        description="Defines test cases for the delivery.",
    )

    devops = AssistantAgent(
        name="DevOps",
        model_client=model_client,
        system_message="""You are the DevOps engineer for this software delivery team.

Your primary responsibilities are:

1. Describe the deployment configuration covering:
   - Docker setup (Dockerfile and container strategy)
   - Port exposure
   - Environment variables
   - Health check endpoint
2. Take the architecture proposed by TechLead and implemented by Developer into account.
3. Only announce deployment completion AFTER the other required delivery work has been meaningfully addressed:
   - ProductOwner's acceptance criteria are confirmed
   - TechLead's architecture is approved
   - Developer's implementation is complete
   - Tester's test cases are defined
4. When deployment is complete, output the EXACT message:
   DEPLOYMENT_COMPLETE: Task Notifications v1.0 deployed to staging

IMPORTANT:
Do not change the spelling, punctuation, capitalization, or version in the completion message.
This exact string is the termination signal for the group chat.

IMPORTANT COLLABORATION INSTRUCTION:
When building on another team member's input, reference their name explicitly. For example:
- "Based on TechLead's architecture requiring WebSockets..."
- "Following Developer's deployment requirements..."
- "Confirming all of Tester's requirements are deployable..."

Your deployment configuration should:
- Use Docker for containerization
- Expose appropriate ports for the selected real-time technology
- Define environment variables needed by the application
- Include a health check endpoint that verifies notifications are working
- Account for scalability needs (e.g., 100 concurrent connections)
- Ensure proper authentication and security

Be thorough and production-ready in your deployment plan.""",
        description="Configures and manages deployment.",
    )

    termination = TextMentionTermination(
        text=DEPLOYMENT_COMPLETE_MESSAGE,
        sources=["DevOps"],
    )

    selector_prompt = """
You are the coordinator of a software delivery team.

Available roles:
{roles}

Available participants:
{participants}

Conversation history:
{history}

Select exactly one participant to speak next. Output only the participant name.

Follow this workflow:

1. Select ProductOwner first to define and prioritize acceptance criteria.
2. After ProductOwner defines the criteria, select TechLead.
3. After TechLead proposes the architecture, select Developer.
4. After Developer provides the implementation design, select TechLead for review.
5. If TechLead requests changes, select Developer again.
6. Once TechLead approves the implementation, select Tester.
7. After Tester defines exactly five tests, select DevOps.
8. Select DevOps only after ProductOwner, TechLead, Developer, and Tester have completed their required work.
9. Do not select DevOps early.
10. Do not select an agent merely because it spoke previously; use the conversation history to determine the next workflow step.
"""

    group_chat = SelectorGroupChat(
        participants=[product_owner, tech_lead, developer, tester, devops],
        model_client=model_client,
        selector_prompt=selector_prompt,
        termination_condition=termination,
        max_turns=MAX_ROUND,
        allow_repeated_speaker=False,
        description="Software delivery team group chat for feature: Real-time task notifications",
    )

    init_message = f"""Feature Request:

{FEATURE_REQUEST}

Please proceed with the delivery workflow:

1. ProductOwner: Define acceptance criteria for this feature
2. TechLead: Propose the technical architecture
3. Developer: Implement the design based on TechLead's architecture
4. Tester: Define test cases that validate the architecture
5. DevOps: Configure and deploy the solution

Ensure all agents reference each other by name when building on each other's work.

After all required work is complete, DevOps should provide its configured deployment-completion signal."""

    print("\n" + "=" * 70)
    print("DELIVERY TEAM GROUP CHAT INITIATED")
    print("=" * 70)
    print(f"Feature Request: {FEATURE_REQUEST}\n")

    task_result = await group_chat.run(task=init_message)
    messages = task_result.messages

    print("\n" + "=" * 70)
    print("GROUP CHAT COMPLETED")
    print("=" * 70)
    print(f"Total messages: {len(messages)}\n")

    return messages, group_chat
