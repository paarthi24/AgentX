# 🤖 AgentX – Multi-Agent AI Research Assistant

An AI-powered research assistant built using Python, Streamlit, Gemini API, and Tavily. AgentX uses a multi-agent architecture to automate research planning, information gathering, report writing, and quality evaluation.

## 🚀 Live Demo

**Try AgentX:** https://agentx-research-assistant.streamlit.app

## 📌 Project Overview

AgentX is a Multi-Agent AI Research Assistant designed to simplify the research process.

Users can enter any research topic, and the system coordinates multiple specialized AI agents to generate a structured research report.

## ✨ Key Features

- AI-powered research planning.
- Automated web research and information gathering.
- AI-generated structured research reports.
- Automated report quality evaluation.
- Reference and source collection.
- PDF report generation.
- Markdown report download.
- Interactive Streamlit interface.

## 🧠 Multi-Agent Architecture

AgentX consists of four specialized agents:

### 1. Planner Agent
Analyzes the research topic and creates relevant research questions.

### 2. Researcher Agent
Collects relevant information and research materials using web search.

### 3. Writer Agent
Generates a structured research report based on the collected information.

### 4. Critic Agent
Reviews the generated report and evaluates its quality.

## 🏗️ Workflow

User Input → Planner Agent → Researcher Agent → Writer Agent → Critic Agent → Final Research Report

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Web application interface |
| Gemini API | AI-powered reasoning and content generation |
| Tavily | Web research and information retrieval |
| ReportLab | PDF report generation |
| Git & GitHub | Version control |

## 📂 Project Structure

```text
AgentX/
│
├── src/
│   └── agentx/
│       ├── agents/
│       │   ├── planner.py
│       │   ├── researcher.py
│       │   ├── writer.py
│       │   └── critic.py
│       │
│       ├── core/
│       │
│       └── ui/
│           └── app.py
│
├── tests/
│   ├── test_planner.py
│   ├── test_researcher.py
│   ├── test_writer.py
│   └── test_critic.py
│
├── requirements.txt
└── README.md
```

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/paarthi24/AgentX.git
```

### 2. Navigate to the Project

```bash
cd AgentX
```

### 3. Create a Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate Virtual Environment

Windows:

```bash
.venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure API Keys

Create a `.env` file in the project root and configure the required API keys using the environment variable names expected by the application.

Never upload your API keys or `.env` file to GitHub.

### 7. Run the Application

```bash
streamlit run src/agentx/ui/app.py
```

## 📄 Report Generation

AgentX supports exporting research reports in:

- PDF format
- Markdown format

## 🎯 Project Objective

The main objective of AgentX is to demonstrate how multiple specialized AI agents can collaborate to automate complex research tasks through an organized workflow.

## 👨‍💻 Developer

**Paarthi Prasad**

AI & Data Science Student

GitHub: https://github.com/paarthi24

---

⭐ If you find this project interesting, consider giving the repository a star!
