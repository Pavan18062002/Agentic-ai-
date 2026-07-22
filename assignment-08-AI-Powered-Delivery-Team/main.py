# filename: main.py
"""Main entry point for the AI-Powered Delivery Team assessment."""

import asyncio
import os
import sys

from dotenv import load_dotenv

from config import DEPLOYMENT_COMPLETE_MESSAGE, TRANSCRIPT_FILE, DELIVERY_REPORT_FILE
from team.group_chat import create_delivery_chat
from agents.documentation_writer import create_documentation_writer_agent
from utils.file_writer import write_transcript, write_file, read_file


async def main():
    """
    Main orchestration for the complete delivery workflow:

    1. Load environment
    2. Validate API key
    3. Create delivery team agents
    4. Run group chat
    5. Extract transcript
    6. Generate delivery report via DocumentationWriter
    7. Save artifacts
    """
    # Load environment variables
    load_dotenv()

    # Validate API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY not found in environment.")
        print("Please create a .env file with: OPENAI_API_KEY=<your-key>")
        sys.exit(1)

    print("Environment validated: OPENAI_API_KEY loaded.")
    print("\nStarting delivery team workflow...\n")

    # Run the delivery group chat
    try:
        messages, group_chat = await create_delivery_chat(api_key)
    except Exception as e:
        print(f"ERROR: Group chat failed: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)

    # Verify group chat completion
    if not messages:
        print("ERROR: No messages generated from group chat.")
        sys.exit(1)

    print("\n" + "=" * 70)
    print("GROUP CHAT COMPLETED")
    print("=" * 70)
    print(f"Total messages: {len(messages)}\n")

    # Save transcript
    write_transcript(messages, TRANSCRIPT_FILE)
    print(f"✓ Transcript saved to: {TRANSCRIPT_FILE}")

    # Read transcript for verification
    transcript_content = read_file(TRANSCRIPT_FILE)

    # Verify termination message
    if DEPLOYMENT_COMPLETE_MESSAGE not in transcript_content:
        print("\nWARNING: Expected termination message not found in transcript.")
        print(f"Expected: {DEPLOYMENT_COMPLETE_MESSAGE}")
    else:
        print("✓ Confirmed DEPLOYMENT_COMPLETE message in transcript")

    # Generate delivery report using DocumentationWriter
    print("\nGenerating delivery report via DocumentationWriter...\n")

    from autogen_ext.models.openai import OpenAIChatCompletionClient
    from autogen_agentchat.messages import TextMessage

    model_client = OpenAIChatCompletionClient(
        model="gpt-4-turbo",
        api_key=api_key,
        temperature=0.7,
    )

    doc_writer = create_documentation_writer_agent(model_client)

    # Prepare the prompt for DocumentationWriter
    report_prompt = f"""Based on this complete delivery team transcript, generate a comprehensive delivery report with these exact five sections:

# Executive Summary

# Technical Design

# Test Coverage

# Deployment Configuration

# Open Questions

Here is the complete transcript from the delivery group chat:

{transcript_content}

Generate the report now using only information actually present in the transcript."""

    # Send message to DocumentationWriter and get response
    try:
        response = await doc_writer.on_messages(
            [TextMessage(content=report_prompt, source="User")],
            cancellation_token=None,
        )

        # Extract report content
        report_content = ""
        if hasattr(response, "chat_message") and response.chat_message:
            report_content = response.chat_message.content
        elif hasattr(response, "messages") and response.messages:
            for msg in response.messages:
                if hasattr(msg, "content"):
                    report_content += str(msg.content) + "\n"

        if not report_content:
            report_content = str(response)

    except Exception as e:
        print(f"Error generating report: {e}")
        import traceback

        traceback.print_exc()
        report_content = f"Error generating report: {e}"

    if not report_content or len(report_content) < 100:
        print("WARNING: Report generation produced minimal output.")

    # Save delivery report
    write_file(report_content, DELIVERY_REPORT_FILE)
    print(f"✓ Delivery report saved to: {DELIVERY_REPORT_FILE}")

    # Print completion summary
    print("\n" + "=" * 70)
    print("WORKFLOW COMPLETE")
    print("=" * 70)
    print("\nGenerated artifacts:")
    print(f"  • Transcript: {TRANSCRIPT_FILE}")
    print(f"  • Delivery Report: {DELIVERY_REPORT_FILE}")
    print("\nTo review the results:")
    print("  • View transcript: type 'type transcript.txt'")
    print("  • View report: type 'type delivery_report.md'")
    print("\n✓ Assessment workflow completed successfully.\n")


if __name__ == "__main__":
    asyncio.run(main())
