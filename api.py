from dotenv import load_dotenv
import os
import shutil
import uuid
import json
import functools
from datetime import datetime
from typing import Dict, Any

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from graph import app as graph_app
from utils.pdf_generator import generate_pdf, get_available_templates
from utils.logger import setup_logger
from utils.gemini_retry import gemini_retry

# Chat imports
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

load_dotenv()

# Setup Logger
logger = setup_logger(__name__)

# Initialize FastAPI
app = FastAPI(title="CV Optimization Agent API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Directories
UPLOAD_DIR = "uploads"
OUTPUT_DIR = "outputs"
SESSIONS_DIR = "sessions"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(SESSIONS_DIR, exist_ok=True)

# In-memory session cache
sessions = {}


# ──────── Session Persistence Helpers ────────


def save_session(session_id: str, data: dict):
    """Save session to JSON file."""
    filepath = os.path.join(SESSIONS_DIR, f"{session_id}.json")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)
    sessions[session_id] = data


def load_session(session_id: str) -> dict | None:
    """Load session from cache or disk."""
    if session_id in sessions:
        return sessions[session_id]
    filepath = os.path.join(SESSIONS_DIR, f"{session_id}.json")
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        sessions[session_id] = data
        return data
    return None


def list_all_sessions() -> list:
    """List all saved sessions with metadata."""
    result = []
    for filename in os.listdir(SESSIONS_DIR):
        if filename.endswith(".json"):
            filepath = os.path.join(SESSIONS_DIR, filename)
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                result.append(
                    {
                        "session_id": filename.replace(".json", ""),
                        "job_title": data.get("jd_analysis", {}).get(
                            "job_title", "Untitled"
                        ),
                        "created_at": data.get("created_at", ""),
                        "template": data.get("template", "modern"),
                    }
                )
            except Exception:
                pass
    # Sort newest first
    result.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return result


# ──────── Pydantic Models ────────


class ChatRequest(BaseModel):
    session_id: str
    message: str


class TemplateRequest(BaseModel):
    session_id: str
    template: str


# ──────── Endpoints ────────


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.get("/templates")
async def get_templates():
    """Returns all available PDF templates."""
    return {"templates": get_available_templates()}


@app.get("/sessions")
async def get_sessions():
    """Returns all saved optimization sessions."""
    return {"sessions": list_all_sessions()}


@app.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """Returns a specific saved session."""
    data = load_session(session_id)
    if not data:
        return JSONResponse(
            status_code=404,
            content={"status": "error", "message": "Session not found."},
        )
    return JSONResponse(
        {
            "status": "success",
            "session_id": session_id,
            "jd_analysis": data.get("jd_analysis"),
            "market_research": data.get("market_research"),
            "gap_analysis": data.get("gap_analysis"),
            "optimized_resume": data.get("optimized_resume"),
            "verification_result": data.get("verification_result"),
            "cv_evaluation": data.get("cv_evaluation"),
            "interview_questions": data.get("interview_questions"),
            "template": data.get("template", "modern"),
            "pdf_url": f"/outputs/optimized_resume_{session_id}.pdf",
        }
    )


@app.post("/optimize")
async def optimize_resume(
    resume_file: UploadFile = File(...), jd_text: str = Form(...)
):
    """Endpoint to optimize a resume based on a job description."""
    session_id = str(uuid.uuid4())
    logger.info(f"Starting optimization session: {session_id}")

    file_ext = os.path.splitext(resume_file.filename)[1]
    file_path = os.path.join(UPLOAD_DIR, f"{session_id}{file_ext}")

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(resume_file.file, buffer)

        initial_state = {
            "resume_file_path": file_path,
            "resume_text": "",
            "jd_text": jd_text,
            "jd_analysis": {},
            "gap_analysis": {},
            "optimized_resume": "",
            "verification_result": {},
            "cv_evaluation": "",
            "interview_questions": "",
            "feedback": "",
            "retry_count": 0,
        }

        final_state = await graph_app.ainvoke(initial_state)

        # Generate PDF with default template
        optimized_content = final_state.get("optimized_resume", "")
        pdf_filename = f"optimized_resume_{session_id}.pdf"
        pdf_path = os.path.join(OUTPUT_DIR, pdf_filename)

        if optimized_content:
            generate_pdf(optimized_content, pdf_path, template="modern")
            pdf_url = f"/outputs/{pdf_filename}"
        else:
            pdf_url = None

        # Save session to disk
        session_data = {
            "created_at": datetime.now().isoformat(),
            "template": "modern",
            "resume_text": final_state.get("resume_text", ""),
            "optimized_resume": optimized_content,
            "jd_text": jd_text,
            "jd_analysis": final_state.get("jd_analysis", {}),
            "market_research": final_state.get("market_research", {}),
            "gap_analysis": final_state.get("gap_analysis", {}),
            "verification_result": final_state.get("verification_result", {}),
            "cv_evaluation": final_state.get("cv_evaluation", ""),
            "interview_questions": final_state.get("interview_questions", ""),
            "chat_history": [],
        }
        save_session(session_id, session_data)

        return JSONResponse(
            {
                "status": "success",
                "session_id": session_id,
                "jd_analysis": final_state.get("jd_analysis"),
                "market_research": final_state.get("market_research"),
                "gap_analysis": final_state.get("gap_analysis"),
                "optimized_resume": optimized_content,
                "verification_result": final_state.get("verification_result"),
                "cv_evaluation": final_state.get("cv_evaluation"),
                "interview_questions": final_state.get("interview_questions"),
                "pdf_url": pdf_url,
            }
        )

    except Exception as e:
        logger.error(f"Error in /optimize: {e}")
        return JSONResponse(
            status_code=500, content={"status": "error", "message": str(e)}
        )
    finally:
        pass


@app.post("/change-template")
async def change_template(request: TemplateRequest):
    """Regenerate PDF with a different template."""
    session_data = load_session(request.session_id)
    if not session_data:
        return JSONResponse(
            status_code=404,
            content={"status": "error", "message": "Session not found."},
        )

    optimized_resume = session_data.get("optimized_resume", "")
    if not optimized_resume:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "No resume to convert."},
        )

    pdf_filename = f"optimized_resume_{request.session_id}.pdf"
    pdf_path = os.path.join(OUTPUT_DIR, pdf_filename)

    try:
        generate_pdf(optimized_resume, pdf_path, template=request.template)
        session_data["template"] = request.template
        save_session(request.session_id, session_data)

        return JSONResponse(
            {
                "status": "success",
                "template": request.template,
                "pdf_url": f"/outputs/{pdf_filename}",
            }
        )
    except Exception as e:
        return JSONResponse(
            status_code=500, content={"status": "error", "message": str(e)}
        )


@app.post("/chat")
async def chat_edit(request: ChatRequest):
    """Chat endpoint for iterative CV editing."""
    session_data = load_session(request.session_id)
    if not session_data:
        return JSONResponse(
            status_code=404,
            content={
                "status": "error",
                "message": "Session not found. Please optimize a resume first.",
            },
        )

    current_resume = session_data["optimized_resume"]
    jd_text = session_data["jd_text"]
    user_message = request.message

    logger.info(
        f"Chat request for session {request.session_id}: {user_message[:50]}..."
    )

    try:
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            temperature=0.7,
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            max_retries=5,
        )

        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    """You are an expert CV editor. The user has already optimized their resume.
They will ask you to make specific edits or improvements.

RULES:
1. Only modify what the user asks for
2. Never fabricate new experience, skills, or jobs
3. Keep professional tone and ATS-friendly formatting
4. Return the FULL updated resume in Markdown format
5. If the user asks a question (not an edit), answer it helpfully

Current Optimized Resume:
{current_resume}

Target Job Description:
{jd_text}
""",
                ),
                ("user", "{user_message}"),
            ]
        )

        chain = prompt | llm | StrOutputParser()

        @gemini_retry(max_retries=5, initial_delay=4.0, backoff_factor=2.0)
        def invoke_chat():
            return chain.invoke(
                {
                    "current_resume": current_resume,
                    "jd_text": jd_text,
                    "user_message": user_message,
                }
            )

        result = invoke_chat()

        is_resume_edit = len(result) > 200 and "#" in result

        if is_resume_edit:
            session_data["optimized_resume"] = result
            pdf_filename = f"optimized_resume_{request.session_id}.pdf"
            pdf_path = os.path.join(OUTPUT_DIR, pdf_filename)
            template = session_data.get("template", "modern")
            generate_pdf(result, pdf_path, template=template)
            pdf_url = f"/outputs/{pdf_filename}"
        else:
            pdf_url = None

        # Update chat history and save
        session_data.setdefault("chat_history", [])
        session_data["chat_history"].append({"role": "user", "content": user_message})
        session_data["chat_history"].append({"role": "assistant", "content": result})
        save_session(request.session_id, session_data)

        return JSONResponse(
            {
                "status": "success",
                "response": result,
                "is_resume_edit": is_resume_edit,
                "updated_resume": session_data["optimized_resume"]
                if is_resume_edit
                else None,
                "pdf_url": pdf_url,
            }
        )

    except Exception as e:
        logger.error(f"Error in /chat: {e}")
        return JSONResponse(
            status_code=500, content={"status": "error", "message": str(e)}
        )


# Serve Generated PDFs
app.mount("/outputs", StaticFiles(directory=OUTPUT_DIR), name="outputs")

# Serve Frontend (Build)
if os.path.exists("frontend/dist"):
    app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
