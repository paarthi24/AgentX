import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from src.agentx.agents.critic import review_research_report


topic = "Digital technologies and AI in healthcare"
report = """# Digital Technologies and AI in Healthcare

## Executive Summary
Digital technologies can support health improvement. The supplied research also notes that the FDA provides information about oversight of AI/ML-enabled medical devices.

## Key Findings
- Digital health includes the use of digital technologies to improve health.
- The FDA provides information about oversight for AI/ML-enabled medical devices.

## Detailed Analysis
The supplied information describes digital health as a broad area. It also identifies FDA oversight information for AI/ML-enabled devices. The supplied sources do not provide measured outcomes or specific implementation results.

## Conclusion
The supplied sources provide context on digital health and medical-device oversight, but do not establish quantified effects.

## References
1. [Digital health](https://www.who.int/health-topics/digital-health)
2. [AI/ML-enabled medical devices](https://www.fda.gov/medical-devices/software-medical-device-samd/artificial-intelligence-and-machine-learning-aiml-enabled-medical-devices)
"""

research_data = [
    {
        "question": "What do these sources say about digital health and AI-enabled devices?",
        "research_text": (
            "Digital technologies can support health improvement. The FDA provides "
            "information about oversight of AI/ML-enabled medical devices."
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

try:
    feedback = review_research_report(topic, report, research_data)
    print("\nAGENTX CRITIC FEEDBACK\n")
    print("overall_status:", feedback["overall_status"])
    print("strengths:", feedback["strengths"])
    print("issues:", feedback["issues"])
    print("suggestions:", feedback["suggestions"])
except Exception as error:
    print("\nAGENTX CRITIC REVIEW FAILED\n")
    print(f"{type(error).__name__}: {error}")
