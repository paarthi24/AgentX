
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


# Load Gemini API key
PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=True)

api_key = os.getenv("GEMINI_API_KEY", "").strip()
client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(
        timeout=60_000,
        retry_options=types.HttpRetryOptions(attempts=1),
    ),
) if api_key else None


MAX_RETRIES = 3
INITIAL_BACKOFF_SECONDS = 1.0


def _temporary_failure(error: Exception) -> bool:
    code = getattr(error, "code", None)
    status_code = getattr(error, "status_code", None)
    if code in (429, 503) or status_code in (429, 503):
        return True
    text = f"{type(error).__name__}: {error}".lower()
    return any(marker in text for marker in (
        "429", "503", "rate limit", "temporarily unavailable", "timeout",
        "timed out", "remoteprotocolerror", "server disconnected", "connection", "reset",
    ))


def _generate_with_retries(prompt: str) -> str:
    last_error = None
    for attempt in range(MAX_RETRIES):
        try:
            response = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
            return (response.text or "").strip()
        except Exception as error:
            last_error = error
            if not _temporary_failure(error) or attempt == MAX_RETRIES - 1:
                raise
            time.sleep(INITIAL_BACKOFF_SECONDS * (2 ** attempt))
    raise RuntimeError("Gemini request failed after retries") from last_error


def write_research_report(
    topic: str,
    research_data: list[dict[str, object]]
) -> str:
    """Write a source-based Markdown research report."""

    if client is None:
        return "Error: GEMINI_API_KEY is not configured."

    if not isinstance(topic, str) or not topic.strip():
        return "Error: A research topic is required."

    if not isinstance(research_data, list) or not research_data:
        return "Error: No research data was supplied."

    prepared_research = []
    references_by_url = {}

    for item in research_data:
        if not isinstance(item, dict):
            continue

        provided_sources = []

        for source in item.get("sources") or []:
            if not isinstance(source, dict):
                continue

            url = str(
                source.get("url") or source.get("source_url") or ""
            ).strip()

            if not url:
                continue

            title = str(source.get("title") or "").strip()
            source_content = str(
                source.get("content") or source.get("body") or ""
            ).strip()

            provided_sources.append({
                "title": title,
                "url": url,
                "content": source_content
            })

            references_by_url[url] = title or url

        prepared_research.append({
            "question": str(item.get("question") or ""),
            "research_text": str(item.get("research_text") or ""),
            "sources": provided_sources,
            "error": str(item.get("error") or "")
        })

    if not any(
        item["research_text"] or item["sources"]
        for item in prepared_research
    ):
        return "Error: No usable research text or sources."

    prompt = (
        "Write a professional research report using only the supplied data. "
        "Do not invent facts, statistics, quotations, titles, or citations. "
        "If evidence is limited, mention it. "
        "Use these sections: Title, Executive Summary, Key Findings, "
        "Detailed Analysis, and Conclusion. "
        "Do not create a References section. The application adds it.\n\n"
        f"Topic: {topic.strip()}\n\n"
        f"Research data:\n"
        f"{json.dumps(prepared_research, ensure_ascii=False, indent=2)}"
    )

    try:
        report_text = _generate_with_retries(prompt)

    except Exception as error:
        return (
            f"Error: Gemini report generation failed "
            f"({type(error).__name__}: {error})"
        )

    if not report_text:
        return "Error: Gemini returned an empty report."

    reference_lines = [
        f"{index}. [{title}]({url})"
        for index, (url, title) in enumerate(
            references_by_url.items(), start=1
        )
    ]   

    references_section = "\n\n## References\n" + (
        "\n".join(reference_lines)
        if reference_lines
        else "No source URLs were supplied."
    )

    return report_text + references_section
