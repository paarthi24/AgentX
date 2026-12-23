import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


# Load the project key explicitly instead of depending on the process working directory.
PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=True)

api_key = os.getenv("GEMINI_API_KEY", "").strip()

if not api_key:
    client = None
else:
    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=60_000,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )


MAX_RETRIES = 3
INITIAL_BACKOFF_SECONDS = 1.0


def _temporary_failure(error: Exception) -> bool:
    """Return True for transient HTTP, timeout, or transport failures."""
    code = getattr(error, "code", None)
    status_code = getattr(error, "status_code", None)
    if code in (429, 503) or status_code in (429, 503):
        return True

    text = f"{type(error).__name__}: {error}".lower()
    temporary_markers = (
        "429", "503", "rate limit", "temporarily unavailable",
        "timeout", "timed out", "remoteprotocolerror",
        "server disconnected", "connection", "reset",
    )
    return any(marker in text for marker in temporary_markers)


def create_research_plan(topic: str) -> str:
    """Break a research topic into smaller questions, with transient retries."""
    if not isinstance(topic, str) or not topic.strip():
        raise ValueError("A non-empty research topic is required.")
    if client is None:
        raise RuntimeError("GEMINI_API_KEY is not configured in the project .env file.")

    prompt = f"""
    You are a research planning agent.

    Break this topic into 4 clear research questions:
    {topic.strip()}

    Return only the numbered questions.
    """

    last_error = None
    for attempt in range(MAX_RETRIES):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
            )
            plan = (response.text or "").strip()
            if not plan:
                raise RuntimeError("Gemini returned an empty research plan.")
            return plan
        except Exception as error:
            last_error = error
            if not _temporary_failure(error) or attempt == MAX_RETRIES - 1:
                raise

            delay = INITIAL_BACKOFF_SECONDS * (2 ** attempt)
            time.sleep(delay)

    raise RuntimeError("Planner request failed after retries") from last_error
