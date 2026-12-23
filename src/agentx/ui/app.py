import re
import sys
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import streamlit as st
import truststore
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate

truststore.inject_into_ssl()


def _markdown_inline(text: str) -> str:
    """Convert supported Markdown inline markup to ReportLab paragraph markup."""
    pattern = re.compile(r"\*\*(.+?)\*\*|\$([^$]+)\$|\[([^\]]+)\]\(([^)]+)\)|`([^`]+)`")

    def replace(match: re.Match[str]) -> str:
        if match.group(1) is not None:
            return f"<b>{_markdown_inline(match.group(1))}</b>"
        if match.group(2) is not None:
            return f"<i>{escape(match.group(2))}</i>"
        if match.group(4) is not None:
            escaped_url = escape(match.group(4), {'"': '&quot;'})
            link_text = escape(match.group(3))
            return f'<link href="{escaped_url}" color="#0000EE">{link_text}</link>'
        if match.group(5) is not None:
            code_text = escape(match.group(5))
            return f'<font name="Courier">{code_text}</font>'
        return escape(match.group(0))

    parts = []
    position = 0
    for match in pattern.finditer(text):
        parts.append(escape(text[position:match.start()]))
        parts.append(replace(match))
        position = match.end()
    parts.append(escape(text[position:]))
    return "".join(parts)


def create_pdf(report: str) -> bytes:
    """Convert report text to PDF bytes using ReportLab and A4 pages."""
    if not isinstance(report, str):
        report = str(report or "")

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=54,
        leftMargin=54,
        topMargin=54,
        bottomMargin=54,
    )
    styles = getSampleStyleSheet()
    styles["BodyText"].fontName = "Helvetica"
    styles["BodyText"].fontSize = 10.5
    styles["BodyText"].leading = 15
    styles["BodyText"].spaceAfter = 7
    styles["Heading1"].fontSize = 18
    styles["Heading1"].leading = 22
    styles["Heading1"].spaceBefore = 16
    styles["Heading1"].spaceAfter = 8
    styles["Heading2"].fontSize = 15
    styles["Heading2"].leading = 19
    styles["Heading2"].spaceBefore = 13
    styles["Heading2"].spaceAfter = 7
    styles["Heading3"].fontSize = 12.5
    styles["Heading3"].leading = 16
    styles["Heading3"].spaceBefore = 10
    styles["Heading3"].spaceAfter = 6
    bullet_style = ParagraphStyle(
        "ReportBullet",
        parent=styles["BodyText"],
        leftIndent=18,
        firstLineIndent=-10,
        bulletIndent=0,
        spaceBefore=2,
        spaceAfter=5,
        leading=15,
    )
    story = []

    for line in report.splitlines():
        stripped = line.strip()
        if not stripped:
            continue

        if stripped.startswith("# "):
            story.append(Paragraph(_markdown_inline(stripped[2:].strip()), styles["Heading1"]))
        elif stripped.startswith("## "):
            story.append(Paragraph(_markdown_inline(stripped[3:].strip()), styles["Heading2"]))
        elif stripped.startswith("### "):
            story.append(Paragraph(_markdown_inline(stripped[4:].strip()), styles["Heading3"]))
        elif re.match(r"^[-*+]\s+", stripped):
            bullet_text = re.sub(r"^[-*+]\s+", "", stripped)
            story.append(Paragraph(_markdown_inline(bullet_text), bullet_style, bulletText="\u2022"))
        else:
            story.append(Paragraph(_markdown_inline(stripped), styles["BodyText"]))

    if not story:
        story.append(Paragraph("No report content was available.", styles["BodyText"]))

    document.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes


# Add the project root so the app can import the src package when run directly.
PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
	sys.path.insert(0, str(PROJECT_ROOT))

from src.agentx.core.orchestrator import run_research_workflow


st.set_page_config(
	page_title="AgentX | Research Workspace",
	page_icon="A",
	layout="wide",
)


# Modern dark blue and violet AgentX theme
st.markdown(
    """
    <style>
    :root {
        --agentx-ink: #e8edff;
        --agentx-muted: #aab6d3;
        --agentx-blue: #579bff;
        --agentx-violet: #9875ff;
        --agentx-border: rgba(151, 169, 220, 0.22);
    }

    [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(ellipse at 10% 10%, rgba(80, 90, 210, 0.22), transparent 40%),
            radial-gradient(ellipse at 90% 20%, rgba(80, 150, 255, 0.16), transparent 38%),
            linear-gradient(135deg, #0b1020, #111a32 55%, #17152f);
        color: var(--agentx-ink);
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    .block-container {
        max-width: 1220px;
        padding-top: 2.5rem;
        padding-bottom: 4rem;
    }

    [data-testid="stAppViewContainer"] :is(h1, h2, h3, p, label) {
        color: var(--agentx-ink) !important;
    }

    [data-testid="stMarkdownContainer"] p,
    [data-testid="stCaptionContainer"] {
        color: var(--agentx-muted) !important;
    }

    [data-testid="stForm"] {
        background: rgba(25, 34, 62, 0.85);
        border: 1px solid var(--agentx-border);
        border-radius: 18px;
        padding: 1.5rem;
        box-shadow: 0 12px 40px rgba(0, 0, 0, 0.2);
    }

    [data-testid="stTextInput"] input {
        background: #202b49 !important;
        border: 1px solid #46577e !important;
        color: #ffffff !important;
        border-radius: 10px;
    }

    [data-testid="stTextInput"] input::placeholder {
        color: #aab6d3 !important;
    }

    [data-testid="stFormSubmitButton"] button,
    [data-testid="stDownloadButton"] button {
        background: linear-gradient(90deg, #526fff, #9565ed) !important;
        border: none !important;
        border-radius: 10px !important;
        color: white !important;
        font-weight: 600 !important;
    }

    [data-testid="stFormSubmitButton"] button p,
    [data-testid="stDownloadButton"] button p {
        color: white !important;
    }

    [data-testid="stFormSubmitButton"] button {
        min-height: 48px;
    }

    [data-testid="stAlert"] {
        background: #202b49 !important;
        border: 1px solid #52658e !important;
        border-radius: 12px;
    }

    [data-testid="stAlert"] p {
        color: #edf1ff !important;
    }

    [data-testid="stExpander"] {
        background: rgba(28, 39, 70, 0.8);
        border: 1px solid var(--agentx-border);
        border-radius: 12px;
    }

    [data-testid="stExpander"] summary {
        color: #e8edff !important;
    }

    [data-testid="stTabs"] button {
        color: #b9c7e8 !important;
    }

    [data-testid="stTabs"] button[aria-selected="true"] {
        color: #a88cff !important;
        border-bottom-color: #9875ff !important;
    }

    a {
        color: #83baff !important;
        font-weight: 600;
    }

    .agent-card {
        background: linear-gradient(145deg, #202b49, #252347);
        border: 1px solid rgba(151, 169, 220, 0.25);
        border-radius: 14px;
        padding: 18px;
        min-height: 105px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
    }

    .agent-name {
        color: #ffffff;
        font-size: 17px;
        font-weight: 700;
        margin-bottom: 12px;
    }

    .agent-status {
        font-size: 13px;
        color: #c4cdec;
    }

    .agent-dot {
        display: inline-block;
        width: 9px;
        height: 9px;
        border-radius: 50%;
        margin-right: 7px;
    }

    .complete { background: #35d6a1; }
    .error { background: #ff6b85; }
    .pending { background: #8793ad; }

    </style>
    """,
    unsafe_allow_html=True,
)


def _agent_state(result: dict[str, object], agent_name: str) -> tuple[str, str]:
	"""Derive a truthful status for each agent from orchestrator output."""
	error_text = str(result.get("error") or "").lower()

	if agent_name == "Planner":
		if result.get("plan"):
			return "complete", "Questions ready"
		if "planner agent" in error_text:
			return "error", "Planner failed"
		return "pending", "Not reached"

	if agent_name == "Researcher":
		research_data = result.get("research_data") or []
		if research_data:
			usable_count = sum(
				1
				for item in research_data
				if isinstance(item, dict)
				and (
					str(item.get("research_text") or "").strip()
					or item.get("sources")
				)
			)
			if usable_count:
				return "complete", f"{usable_count} question(s) researched"
		if "researcher agent" in error_text:
			return "error", "Researcher failed"
		return "pending", "No results"

	if agent_name == "Writer":
		if result.get("report"):
			return "complete", "Report drafted"
		if "writer agent" in error_text:
			return "error", "Writer failed"
		return "pending", "Not reached"

	critic_feedback = result.get("critic_feedback")
	if isinstance(critic_feedback, dict):
		status = critic_feedback.get("overall_status")
		if status in {"PASS", "NEEDS_REVISION"}:
			return "complete", f"Review: {status}"
	if "critic agent" in error_text:
		return "error", "Critic failed"
	return "pending", "Not reached"



def _render_agent_progress(result: dict[str, object]) -> None:
    """Show attractive status cards for each agent."""
    st.subheader("Agent Progress")

    columns = st.columns(4)

    for column, agent_name in zip(
        columns, ("Planner", "Researcher", "Writer", "Critic")
    ):
        state, detail = _agent_state(result, agent_name)

        if state == "complete":
            dot_class = "complete"
            status_text = "Completed"
        elif state == "error":
            dot_class = "error"
            status_text = "Failed"
        else:
            dot_class = "pending"
            status_text = "Pending"

        with column:
            st.markdown(
                f"""
                <div class="agent-card">
                    <div class="agent-name">{agent_name}</div>
                    <div class="agent-status">
                        <span class="agent-dot {dot_class}"></span>
                        {status_text}
                    </div>
                    <div class="agent-status">{detail}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )



def _friendly_error(error_text: object) -> str:
	"""Turn common API failures into concise user guidance."""
	text = str(error_text or "")
	lower_text = text.lower()
	if "503" in text or "currently experiencing high demand" in lower_text or "unavailable" in lower_text:
		return "Gemini is temporarily unavailable or experiencing high demand (503). Please wait briefly and try again."
	if "429" in text or "rate limit" in lower_text or "quota" in lower_text:
		return "The API quota or rate limit was reached. Please check your Gemini/Tavily account limits and try again later."
	return text


def _collect_sources(research_data: object) -> list[dict[str, str]]:
	"""Collect unique source links from the Researcher Agent output."""
	sources_by_url = {}
	if not isinstance(research_data, list):
		return []

	for item in research_data:
		if not isinstance(item, dict):
			continue
		question = str(item.get("question") or "")
		for source in item.get("sources") or []:
			if not isinstance(source, dict):
				continue
			url = str(source.get("url") or source.get("source_url") or "").strip()
			if not url:
				continue
			sources_by_url[url] = {
				"title": str(source.get("title") or url),
				"url": url,
				"content": str(source.get("content") or source.get("body") or ""),
				"question": question,
			}
	return list(sources_by_url.values())


st.title("AgentX")
st.subheader("Multi-Agent AI Research Assistant")

with st.form("research_form", clear_on_submit=False):
	topic = st.text_input(
		"Research topic",
		placeholder="For example: How is AI changing healthcare?",
	)
	submitted = st.form_submit_button("Start Research", type="primary", use_container_width=True)

if submitted:
	with st.spinner("Running the research workflow..."):
		try:
			st.session_state["agentx_result"] = run_research_workflow(topic)
		except Exception as error:
			# Catch unexpected errors too, so one failure does not crash the interface.
			st.session_state["agentx_result"] = {
				"topic": topic,
				"plan": None,
				"research_data": [],
				"report": "",
				"critic_feedback": None,
				"status": "error",
				"error": f"Unexpected workflow error ({type(error).__name__}: {error})",
				"warnings": [],
			}

result = st.session_state.get("agentx_result")
if result:
	_render_agent_progress(result)

	status = str(result.get("status") or "error")
	if status == "completed":
		st.success("Research complete")
	elif status == "completed_with_warnings":
		st.warning("Research complete with warnings")
	elif status == "needs_revision":
		st.warning("The Critic recommends further revision")
	else:
		st.error("Research workflow did not complete")

	for warning in result.get("warnings") or []:
		st.warning(str(warning))
	if result.get("error"):
		st.error(_friendly_error(result["error"]))

	plan = result.get("plan")
	research_data = result.get("research_data") or []
	report = str(result.get("report") or "")
	critic_feedback = result.get("critic_feedback") or {}

	plan_tab, sources_tab, report_tab, critic_tab = st.tabs(
		["Research plan", "Sources", "Final report", "Critic review"]
	)

	with plan_tab:
		st.subheader("Research questions")
		if isinstance(plan, str) and plan.strip():
			questions = [line.strip() for line in plan.splitlines() if line.strip()]
			for question in questions:
				cleaned_question = re.sub(r'^\\s*\\d+[.)]\\s*', '', question)
				st.markdown(f"- {cleaned_question}")
		else:
			st.caption("No research plan is available.")

	with sources_tab:
		st.subheader("Research sources")
		sources = _collect_sources(research_data)
		if sources:
			st.caption(f"{len(sources)} unique source(s)")
			for index, source in enumerate(sources, start=1):
				with st.expander(f"{index}. {source['title']}"):
					if source["question"]:
						st.caption(f"Research question: {source['question']}")
					st.markdown(f"[Open source]({source['url']})")
					if source["content"]:
						st.write(source["content"])
		else:
			st.caption("No source links were returned.")

	with report_tab:
		st.subheader("Final research report")
		if report:
			filename_topic = re.sub(r"[^A-Za-z0-9_-]+", "-", str(result.get("topic") or "research"))
			filename_topic = filename_topic.strip("-")[:60] or "research-report"
			st.download_button(
				"Download Report (.md)",
				data=report,
				file_name=f"{filename_topic}.md",
				mime="text/markdown",
			)
			st.markdown(report)
			try:
				pdf_data = create_pdf(report)
				st.download_button(
					label="📄 Download Report (PDF)",
					data=pdf_data,
					file_name=f"{filename_topic}.pdf",
					mime="application/pdf",
					key="download_pdf",
				)
			except Exception as error:
				st.error(f"PDF export failed ({type(error).__name__}: {error})")
		else:
			st.caption("No report was generated.")

	with critic_tab:
		st.subheader("Critic feedback")
		if isinstance(critic_feedback, dict) and critic_feedback:
			critic_status = critic_feedback.get("overall_status", "Unavailable")
			if critic_status == "PASS":
				st.success(f"Final status: {critic_status}")
			elif critic_status == "NEEDS_REVISION":
				st.warning(f"Final status: {critic_status}")
			else:
				st.info(f"Final status: {critic_status}")

			for field_name, heading in (
				("strengths", "Strengths"),
				("issues", "Issues"),
				("suggestions", "Suggestions"),
			):
				st.markdown(f"**{heading}**")
				entries = critic_feedback.get(field_name) or []
				if isinstance(entries, str):
					entries = [entries]
				if entries:
					for entry in entries:
						st.markdown(f"- {entry}")
				else:
					st.caption("None")
		else:
			st.caption("Critic feedback is unavailable.")

