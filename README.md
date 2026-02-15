---
title: AI CV Optimization Agent
emoji: 🚀
colorFrom: blue
colorTo: slate
sdk: docker
app_port: 7860
---

# Agentic AI Homework 1: Multi-Agent Resume Optimization App

**Course**: Agentic AI - Multi Agents Collaboration Design Pattern  
**Submission By**: [Your Name/ID]  
**Pattern**: Feedback/Verification Loop with Tool Use (LangGraph)

## Overview

This is a multi-agent application designed to optimize a user's resume for a specific job description. It uses a **LangGraph** workflow to coordinate specialized agents (Parser, Analyzer, Gap Finder, Writer, Verifier) to ensure the optimized resume is both targeted and **factually accurate** (hallucination-free).

**Deployed Space**: [Link to your Hugging Face Space]

## Key Features

- **Multi-Agent Architecture**: 5 specialized agents working in a graph state machine.
- **Verification Loop**: A feedback loop where a `VerificationAgent` critiques the `RewriteAgent`'s output, forcing corrections if "lies" are detected.
- **Tool Use**: Agents use tools like `ResumeParser` and `SkillsRetriever` (simulated RAG) to augment their capabilities.
- **Dual UI**:
  - **Reaction/FastAPI**: Modern, responsive web app with live preview.
  - **Streamlit**: Classic debug interface (legacy).
- **PDF Export**: Auto-generates a clean PDF of the optimized resume.

## Architecture

See `architecture/` for detailed diagrams and checklists.

- **Workflow**: `architecture/workflow.mermaid`
- **Safety**: `architecture/safety.md`
- **Evaluation**: `architecture/evaluation.md`

## Setup & Usage

### Prerequisites

- Python 3.9+
- Node.js 18+ (for Frontend build)
- Google Gemini API Key (GOOGLE_API_KEY)

### 1. Installation

```bash
git clone <repo_url>
cd CV_Optimization_Agent

# Backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt

# Frontend
cd frontend
npm install
npm run build
cd ..
```

### 2. Running Locally (Docker - Recommended)

The easiest way to run the full stack:

```bash
docker build -t cv-agent .
docker run -p 7860:7860 --env GOOGLE_API_KEY=your_key_here cv-agent
```

Access the app at `http://localhost:7860`.

### 3. Running Locally (Manual)

Start the Backend:

```bash
python api.py
```

(Ensure `frontend/dist` exists if you want the UI, otherwise use the API docs at `http://localhost:8000/docs`)

### 4. Running the Streamlit App (Legacy/Debug)

```bash
streamlit run app.py
```

## Project Structure

- `api.py`: FastAPI backend entry point.
- `graph.py`: LangGraph state machine definition.
- `agents/`: Individual agent logic.
- `tools/`: Custom tools (`ResumeParser`, `SkillsRetriever`).
- `frontend/`: React application source.
- `architecture/`: Documentation deliverables.
