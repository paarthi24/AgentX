import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from src.agentx.agents.writer import write_research_report


topic = "Applications and considerations for AI in healthcare"
research_data = [
    {
        "question": "How is AI being applied in healthcare, and what considerations matter?",
        "research_text": (
            "AI tools are used to support clinical workflows, analyze medical data, "
            "and assist with health-related decisions. Their use requires attention "
            "to safety, effectiveness, and responsible implementation."
        ),
        "sources": [
            {
                "title": "Digital health",
                "url": "https://www.who.int/health-topics/digital-health",
                "content": (
                    "The World Health Organization describes digital health as an "
                    "area that includes using digital technologies to improve health."
                ),
            },
            {
                "title": "Artificial Intelligence and Machine Learning (AI/ML)-Enabled Medical Devices",
                "url": "https://www.fda.gov/medical-devices/software-medical-device-samd/artificial-intelligence-and-machine-learning-aiml-enabled-medical-devices",
                "content": (
                    "The U.S. Food and Drug Administration provides information on "
                    "AI/ML-enabled medical devices and their oversight."
                ),
            },
        ],
        "error": None,
    }
]

report = write_research_report(topic, research_data)

if report.startswith("Error:"):
    print("\nAGENTX WRITER FAILED\n")
    print(report)
else:
    print("\nAGENTX WRITER REPORT\n")
    print(report)
