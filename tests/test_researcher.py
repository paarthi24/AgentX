
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from src.agentx.agents.researcher import research_questions

questions = [
    "What are the latest applications of AI in healthcare?"
]

results = research_questions(questions)

print("\nAGENTX RESEARCHER OUTPUT\n")

for item in results:
    print(item)
