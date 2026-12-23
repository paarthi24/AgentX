import json
import os
import re
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from tavily import TavilyClient


# Load the API key from the project's root .env file.
PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=True)

gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
tavily_api_key = os.getenv("TAVILY_API_KEY", "").strip()

client = genai.Client(
    api_key=gemini_api_key,
    http_options=types.HttpOptions(
        timeout=60_000,
        retry_options=types.HttpRetryOptions(attempts=1),
    ),
) if gemini_api_key else None
tavily_client = TavilyClient(api_key=tavily_api_key) if tavily_api_key else None


MAX_RETRIES = 3
INITIAL_BACKOFF_SECONDS = 1.0


def _temporary_failure(error: Exception) -> bool:
    """Identify temporary Gemini transport and service failures."""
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
    """Call Gemini with bounded exponential backoff for temporary failures."""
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


def research_questions(questions: str | list[str]) -> list[dict[str, object]]:
	"""Find web sources with Tavily and summarize them with Gemini.

	The input may be the Planner Agent's numbered text or a list of questions.
	Each returned item contains the question, research text, actual Tavily
	sources, and any error or missing-data message.
	"""
	question_list = questions.splitlines() if isinstance(questions, str) else questions
	research_data = []

	for question_text in question_list:
		# Remove numbering such as "1." or "2)" from Planner Agent output.
		question = re.sub(r"^\s*\d+[.)]\s*", "", question_text).strip()
		if not question:
			continue

		research_text = ""
		sources = []
		error_message = None

		if tavily_client is None:
			error_message = "TAVILY_API_KEY is not configured in the project .env file or environment."
		else:
			try:
				search_response = tavily_client.search(
					query=question,
					max_results=5,
					search_depth="basic",
				)
				search_results = search_response.get("results", [])
				sources_by_url = {}
				for result in search_results:
					url = str(result.get("url") or "").strip()
					if not url:
						continue
					sources_by_url[url] = {
						"title": str(result.get("title") or ""),
						"url": url,
						"content": str(result.get("content") or ""),
					}
				sources = list(sources_by_url.values())
			except Exception as error:
				error_message = f"{type(error).__name__}: {error}"

			if error_message is None and not sources:
				error_message = "Tavily returned no usable search results."
			elif error_message is None and client is None:
				error_message = "GEMINI_API_KEY is not configured in the project .env file or environment."
			elif error_message is None:
				prompt = (
					"Write a structured research summary for the question using only the "
					"search results provided below. Do not add outside facts or invent "
					"citations. If the results do not support a detail, state that it is "
					"not established by the supplied sources. Organize the response with "
					"a short Summary, Key Findings, and Limitations section.\n\n"
					f"Question: {question}\n\n"
					f"Search results:\n{json.dumps(sources, ensure_ascii=False, indent=2)}"
				)
				try:
					research_text = _generate_with_retries(prompt)
					if not research_text:
						error_message = "Gemini returned an empty research response."
				except Exception as error:
					error_message = f"{type(error).__name__}: {error}"

		research_data.append(
			{
				"question": question,
				"research_text": research_text,
				"sources": sources,
				"error": error_message,
			}
		)

	return research_data