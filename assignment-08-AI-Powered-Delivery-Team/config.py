"""Configuration constants for the AI-Powered Delivery Team assessment."""

# Feature request that initiates the group chat
FEATURE_REQUEST = (
    "Add real-time task status notifications so that team members are "
    "instantly alerted via the app when any of their assigned tasks are updated."
)

# Group chat configuration
MAX_ROUND = 15
SPEAKER_SELECTION_METHOD = "auto"

# Exact termination message
DEPLOYMENT_COMPLETE_MESSAGE = "DEPLOYMENT_COMPLETE: Task Notifications v1.0 deployed to staging"

# Model configuration
MODEL_NAME = "gpt-4-turbo"
TEMPERATURE = 0.7
MAX_TOKENS = 2048

# File outputs
TRANSCRIPT_FILE = "transcript.txt"
DELIVERY_REPORT_FILE = "delivery_report.md"
