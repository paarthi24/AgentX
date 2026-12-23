
import sys
from pathlib import Path

# Add the project root to Python's import path
ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from src.agentx.agents.planner import create_research_plan

topic = "Impact of Artificial Intelligence on employment in India"

result = create_research_plan(topic)

print("\nAGENTX PLANNER OUTPUT\n")
print(result)
