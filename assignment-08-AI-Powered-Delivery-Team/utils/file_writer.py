"""Utility functions for file operations."""


def write_transcript(messages, filename):
    """
    Write conversation messages to a transcript file.

    Args:
        messages: List of message dictionaries from group chat.
        filename: Output filename for transcript.
    """
    with open(filename, 'w', encoding='utf-8') as f:
        for msg in messages:
            if isinstance(msg, dict):
                speaker = msg.get('name', 'Unknown')
                content = msg.get('content', '')
            else:
                # Handle message objects with attributes
                speaker = getattr(msg, 'name', 'Unknown')
                content = getattr(msg, 'content', '')

            f.write(f"\n{'='*70}\n")
            f.write(f"SPEAKER: {speaker}\n")
            f.write(f"{'='*70}\n")
            f.write(f"{content}\n")


def write_file(content, filename):
    """
    Write content to a file.

    Args:
        content: String content to write.
        filename: Output filename.
    """
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(content)


def read_file(filename):
    """
    Read content from a file.

    Args:
        filename: Input filename.

    Returns:
        File content as string.
    """
    with open(filename, 'r', encoding='utf-8') as f:
        return f.read()
