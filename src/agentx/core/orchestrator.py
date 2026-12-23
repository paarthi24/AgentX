import json

from src.agentx.agents.critic import review_research_report
from src.agentx.agents.planner import create_research_plan
from src.agentx.agents.researcher import research_questions
from src.agentx.agents.writer import write_research_report


def _critic_api_error(feedback: dict[str, object]) -> str | None:
	"""Return API-related failure text instead of treating it as editorial feedback."""
	issues = feedback.get("issues") or []
	if isinstance(issues, str):
		issues = [issues]
	markers = (
		"gemini review failed",
		"gemini returned an empty review response",
		"gemini returned feedback that was not valid json",
		"gemini_api_key is not configured",
	)
	failures = [
		str(issue)
		for issue in issues
		if any(marker in str(issue).lower() for marker in markers)
	]
	return "; ".join(failures) if failures else None


def run_research_workflow(topic: str) -> dict[str, object]:
	"""Run the research agents in order and allow at most one report revision."""
	result: dict[str, object] = {
		"topic": topic,
		"plan": None,
		"research_data": [],
		"report": "",
		"critic_feedback": None,
		"status": "error",
		"error": None,
		"warnings": [],
	}

	if not isinstance(topic, str) or not topic.strip():
		result["error"] = "A non-empty research topic is required."
		return result

	try:
		plan = create_research_plan(topic.strip())
	except Exception as error:
		result["error"] = f"Planner Agent failed ({type(error).__name__}: {error})"
		return result
	if not isinstance(plan, str) or not plan.strip():
		result["error"] = "Planner Agent returned no research questions."
		return result
	result["plan"] = plan

	try:
		research_data = research_questions(plan)
	except Exception as error:
		result["error"] = f"Researcher Agent failed ({type(error).__name__}: {error})"
		return result
	if not isinstance(research_data, list):
		result["error"] = "Researcher Agent returned data in an unexpected format."
		return result
	result["research_data"] = research_data

	usable_research = []
	warnings = []
	for item in research_data:
		if not isinstance(item, dict):
			warnings.append("Skipped a research result that was not a dictionary.")
			continue

		question = str(item.get("question") or "Unnamed research question")
		research_text = str(item.get("research_text") or "").strip()
		sources = item.get("sources") or []
		has_source_data = isinstance(sources, list) and any(
			isinstance(source, dict)
			and any(
				str(source.get(field) or "").strip()
				for field in ("url", "source_url", "content", "body")
			)
			for source in sources
		)
		question_error = str(item.get("error") or "").strip()
		if question_error:
			warnings.append(f"Research issue for '{question}': {question_error}")

		# Keep partial results when real text or source data exists, even if one
		# part of the Researcher operation reported an error.
		if research_text or has_source_data:
			usable_research.append(item)
		elif not question_error:
			warnings.append(f"No usable research text or sources were returned for '{question}'.")

	result["warnings"] = warnings
	if not usable_research:
		result["error"] = "Researcher Agent returned no usable research results."
		return result

	try:
		report = write_research_report(topic.strip(), usable_research)
	except Exception as error:
		result["error"] = f"Writer Agent failed ({type(error).__name__}: {error})"
		return result
	if not isinstance(report, str) or not report.strip() or report.startswith("Error:"):
		result["error"] = report if isinstance(report, str) and report.startswith("Error:") else "Writer Agent returned an empty report."
		return result
	result["report"] = report

	try:
		critic_feedback = review_research_report(topic.strip(), report, usable_research)
	except Exception as error:
		result["error"] = f"Critic Agent failed ({type(error).__name__}: {error})"
		return result
	if not isinstance(critic_feedback, dict):
		result["error"] = "Critic Agent returned feedback in an unexpected format."
		return result
	result["critic_feedback"] = critic_feedback

	critic_status = critic_feedback.get("overall_status")
	if critic_status not in {"PASS", "NEEDS_REVISION"}:
		result["error"] = "Critic Agent returned an invalid overall_status."
		return result

	critic_error = _critic_api_error(critic_feedback)
	if critic_error:
		result["error"] = "Critic Agent could not complete its review: " + critic_error
		return result

	if critic_status == "NEEDS_REVISION":
		# Writer accepts topic and research data, not a separate feedback argument.
		# Add a clearly labeled editorial note so it applies feedback without
		# treating that feedback as new research evidence.
		revision_note = {
			"question": "Editorial revision guidance (not a research question or source)",
			"research_text": json.dumps(
				{
					"instruction": "Apply this feedback to the report; do not treat it as factual evidence.",
					"strengths": critic_feedback.get("strengths", []),
					"issues": critic_feedback.get("issues", []),
					"suggestions": critic_feedback.get("suggestions", []),
				},
				ensure_ascii=False,
			),
			"sources": [],
			"error": "",
		}
		try:
			revised_report = write_research_report(
				topic.strip(),
				usable_research + [revision_note],
			)
		except Exception as error:
			result["error"] = f"Writer Agent revision failed ({type(error).__name__}: {error})"
			return result
		if not isinstance(revised_report, str) or not revised_report.strip() or revised_report.startswith("Error:"):
			result["error"] = (
				revised_report
				if isinstance(revised_report, str) and revised_report.startswith("Error:")
				else "Writer Agent returned an empty revised report."
			)
			return result
		result["report"] = revised_report

		try:
			critic_feedback = review_research_report(
				topic.strip(),
				revised_report,
				usable_research,
			)
		except Exception as error:
			result["error"] = f"Critic Agent failed after revision ({type(error).__name__}: {error})"
			return result
		if not isinstance(critic_feedback, dict):
			result["error"] = "Critic Agent returned feedback in an unexpected format after revision."
			return result
		result["critic_feedback"] = critic_feedback
		if critic_feedback.get("overall_status") not in {"PASS", "NEEDS_REVISION"}:
			result["error"] = "Critic Agent returned an invalid overall_status after revision."
			return result
		critic_error = _critic_api_error(critic_feedback)
		if critic_error:
			result["error"] = "Critic Agent could not complete its review after revision: " + critic_error
			return result
		if critic_feedback.get("overall_status") == "NEEDS_REVISION":
			result["status"] = "needs_revision"
			result["warnings"] = warnings + ["Critic Agent still recommends revision after the single allowed revision."]
			return result

	result["status"] = "completed_with_warnings" if warnings else "completed"
	return result
