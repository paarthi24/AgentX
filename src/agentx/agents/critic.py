import json
import os
import re
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


# Load the same Gemini API key used by the other agents.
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


def review_research_report(
	topic: str,
	report: str,
	research_data: list[dict[str, object]],
) -> dict[str, object]:
	"""Review a report against supplied research and return structured feedback."""
	feedback: dict[str, object] = {
		"overall_status": "NEEDS_REVISION",
		"strengths": [],
		"issues": [],
		"suggestions": [],
	}
	issues: list[str] = []
	suggestions: list[str] = []

	# Reject incomplete inputs before making an API request.
	if not isinstance(topic, str) or not topic.strip():
		issues.append("A research topic was not provided.")
	if not isinstance(report, str) or not report.strip():
		issues.append("The report is empty or was not provided.")
	if not isinstance(research_data, list) or not research_data:
		issues.append("No research data was supplied for factual comparison.")
	if issues:
		feedback["issues"] = issues
		feedback["suggestions"] = ["Provide the missing input and run the review again."]
		return feedback
	if client is None:
		feedback["issues"] = ["GEMINI_API_KEY is not configured in the project .env file or environment."]
		feedback["suggestions"] = ["Configure the Gemini API key, then run the review again."]
		return feedback

	# Prepare the exact evidence and URLs the Critic is allowed to consider.
	prepared_research = []
	supplied_urls = set()
	for item in research_data:
		if not isinstance(item, dict):
			continue

		prepared_sources = []
		for source in item.get("sources") or []:
			if not isinstance(source, dict):
				continue
			url = str(source.get("url") or source.get("source_url") or "").strip()
			if not url:
				continue
			supplied_urls.add(url)
			prepared_sources.append(
				{
					"title": str(source.get("title") or ""),
					"url": url,
					"content": str(source.get("content") or source.get("body") or ""),
				}
			)
		prepared_research.append(
			{
				"question": str(item.get("question") or ""),
				"research_text": str(item.get("research_text") or ""),
				"sources": prepared_sources,
				"error": str(item.get("error") or ""),
			}
		)

	# Check headings and URLs locally so objective omissions are not left to the model.
	required_sections = (
		"Executive Summary",
		"Key Findings",
		"Detailed Analysis",
		"Conclusion",
		"References",
	)
	missing_sections = [
		section
		for section in required_sections
		if not re.search(rf"(?im)^\s*#{{0,6}}\s*{re.escape(section)}\b", report)
	]
	if not re.search(r"(?m)^\s*#\s+\S", report) and not re.search(r"(?im)^\s*Title\s*:", report):
		missing_sections.insert(0, "Title")
	if missing_sections:
		issues.append("Missing report section(s): " + ", ".join(missing_sections) + ".")
		suggestions.append("Add the missing report section(s) using clear headings.")

	references_match = re.search(r"(?im)^\s*(?:#{1,6}\s*)?References\s*:??\s*$", report)
	reference_text = report[references_match.end():] if references_match else ""
	report_urls = {
		url.rstrip(".,;:")
		for url in re.findall(r"https?://[^\s\])>\"']+", reference_text)
	}
	unsupported_urls = report_urls - supplied_urls
	missing_urls = supplied_urls - report_urls
	if unsupported_urls:
		issues.append("References contain URL(s) not present in the supplied research data.")
		suggestions.append("Remove unsupported reference URLs or replace them with supplied source URLs.")
	if not supplied_urls:
		issues.append("The supplied research data contains no source URLs to validate references against.")
		suggestions.append("Provide research data with source URLs and cite only those URLs.")
	elif missing_urls:
		issues.append("One or more supplied source URLs are missing from the report's References section.")
		suggestions.append("Add the relevant supplied source URLs to the References section.")

	prompt = (
		"You are reviewing a research report against only the research data supplied below. "
		"Do not use external knowledge, perform external verification, or invent facts. "
		"Check factual consistency claim by claim, clarity, relevance to the topic, "
		"completeness, repetition, unsupported claims, missing sections, and whether "
		"references match the supplied URLs. Treat any fact not supported by the supplied "
		"research as unsupported. Return only a JSON object with exactly these keys: "
		"overall_status (PASS or NEEDS_REVISION), strengths (array of strings), "
		"issues (array of strings), suggestions (array of strings). Use NEEDS_REVISION "
		"if any meaningful issue or unsupported claim exists.\n\n"
		f"Topic:\n{topic.strip()}\n\n"
		f"Report:\n{report}\n\n"
		f"Supplied research data:\n{json.dumps(prepared_research, ensure_ascii=False, indent=2)}"
	)

	try:
		response_text = _generate_with_retries(prompt)
	except Exception as error:
		feedback["issues"] = issues + [f"Gemini review failed ({type(error).__name__}: {error})."]
		feedback["suggestions"] = suggestions + ["Resolve the API error and run the review again."]
		return feedback

	if not response_text:
		feedback["issues"] = issues + ["Gemini returned an empty review response."]
		feedback["suggestions"] = suggestions + ["Retry the review after confirming the Gemini service is available."]
		return feedback

	# Accept plain JSON or JSON wrapped in a Markdown code fence.
	cleaned_response = re.sub(r"^```(?:json)?\s*|\s*```$", "", response_text, flags=re.IGNORECASE)
	try:
		model_feedback = json.loads(cleaned_response)
	except json.JSONDecodeError:
		feedback["issues"] = issues + ["Gemini returned feedback that was not valid JSON."]
		feedback["suggestions"] = suggestions + ["Retry the review or request valid structured feedback."]
		return feedback

	def as_string_list(value: object) -> list[str]:
		"""Normalize model feedback fields to lists of readable strings."""
		if isinstance(value, str):
			return [value] if value.strip() else []
		if isinstance(value, list):
			return [str(entry).strip() for entry in value if str(entry).strip()]
		return []

	strengths = as_string_list(model_feedback.get("strengths"))
	model_issues = as_string_list(model_feedback.get("issues"))
	model_suggestions = as_string_list(model_feedback.get("suggestions"))
	all_issues = list(dict.fromkeys(issues + model_issues))
	all_suggestions = list(dict.fromkeys(suggestions + model_suggestions))
	model_status = str(model_feedback.get("overall_status", "")).upper()

	# Local checks take priority over a model response that incorrectly says PASS.
	status = "PASS" if model_status == "PASS" and not all_issues else "NEEDS_REVISION"
	return {
		"overall_status": status,
		"strengths": strengths,
		"issues": all_issues,
		"suggestions": all_suggestions,
	}
