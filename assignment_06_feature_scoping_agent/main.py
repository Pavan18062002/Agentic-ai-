
import sys
from dotenv import load_dotenv

# Load environment variables such as OPENAI_API_KEY from the local .env file.
load_dotenv()

from cli import main, run_auto

if __name__ == "__main__":
    # python main.py --auto  → runs both test features non-interactively
    # python main.py         → interactive loop
    if "--auto" in sys.argv:
        run_auto()
    else:
        main()
