import operator
from typing import Annotated
from typing_extensions import TypedDict


class AgentState(TypedDict):
    request: str                                      # Original feature request
    plan: list                                        # List of plan steps from Planner
    current_step_idx: int                             # Index of current step being executed
    execution_log: Annotated[list, operator.add]      # Accumulates one entry per step
    review: dict                                      # Final review from Reviewer
