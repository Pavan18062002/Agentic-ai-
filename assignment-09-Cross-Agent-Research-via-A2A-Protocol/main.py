from __future__ import annotations

import argparse
import uvicorn

from config import (
    RESEARCH_AGENT_HOST,
    RESEARCH_AGENT_PORT,
    WRITER_AGENT_HOST,
    WRITER_AGENT_PORT,
)
from research_agent import app as research_app
from writer_agent import app as writer_app


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Launch either ResearchAgent or WriterAgent as an independent FastAPI service."
    )
    parser.add_argument(
        "service",
        choices=["research", "writer"],
        help="The service to launch. Use 'research' for ResearchAgent or 'writer' for WriterAgent.",
    )
    args = parser.parse_args()

    if args.service == "research":
        uvicorn.run(
            research_app,
            host=RESEARCH_AGENT_HOST,
            port=RESEARCH_AGENT_PORT,
            log_level="info",
        )
    else:
        uvicorn.run(
            writer_app,
            host=WRITER_AGENT_HOST,
            port=WRITER_AGENT_PORT,
            log_level="info",
        )


if __name__ == "__main__":
    main()
