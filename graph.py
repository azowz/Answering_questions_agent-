from typing import TypedDict, Dict, Any
from langgraph.graph import StateGraph, END

# Import Agents
from agents.resume_parser import ResumeParser
from agents.jd_analyzer import JDAnalyzer
from agents.gap_agent import GapAgent
from agents.rewrite_agent import RewriteAgent
from agents.verification_agent import VerificationAgent
from tools.skills_retriever import retrieve_skill_definition
from tools.salary_estimator import estimate_salary
from tools.interview_generator import generate_interview_questions


# Define the Agent State
class AgentState(TypedDict):
    resume_file_path: str
    resume_text: str
    jd_text: str
    jd_analysis: Dict[str, Any]
    market_research: Dict[str, Any]
    gap_analysis: Dict[str, Any]
    optimized_resume: str
    verification_result: Dict[str, Any]
    interview_questions: str
    cv_evaluation: str
    feedback: str
    retry_count: int


# ──────────── Node Functions ────────────


def parse_resume_node(state: AgentState):
    """Parses the resume file."""
    print("---NODE: PARSE RESUME---")
    file_path = state.get("resume_file_path")
    parser = ResumeParser()

    try:
        if file_path.endswith(".pdf"):
            text = parser._parse_pdf(file_path)
        elif file_path.endswith(".docx"):
            text = parser._parse_docx(file_path)
        else:
            text = parser._parse_txt(file_path)
    except Exception:
        text = ""

    return {"resume_text": text}


def analyze_jd_node(state: AgentState):
    """Analyzes the Job Description."""
    print("---NODE: ANALYZE JD---")
    jd_text = state.get("jd_text")
    agent = JDAnalyzer()
    return agent.analyze(jd_text)


def market_research_node(state: AgentState):
    """Performs market research using tools."""
    print("---NODE: MARKET RESEARCH---")
    jd_analysis = state.get("jd_analysis", {})
    job_title = jd_analysis.get("job_title", "Unknown Role")
    skills = jd_analysis.get("required_skills", [])

    try:
        salary_info = estimate_salary.invoke(
            {"job_title": job_title, "location": "Remote"}
        )
    except Exception as e:
        salary_info = f"Could not estimate salary: {e}"

    skill_definitions = {}
    for skill in skills[:3]:
        try:
            definition = retrieve_skill_definition.invoke({"skill_name": skill})
            skill_definitions[skill] = definition
        except Exception:
            pass

    return {
        "market_research": {
            "salary_estimate": salary_info,
            "skill_definitions": skill_definitions,
        }
    }


def analyze_gap_node(state: AgentState):
    """Performs Gap Analysis."""
    print("---NODE: GAP ANALYSIS---")
    resume_text = state.get("resume_text")
    jd_text = state.get("jd_text")
    agent = GapAgent()
    return agent.analyze(resume_text, jd_text)


def rewrite_resume_node(state: AgentState):
    """Rewrites the resume based on analysis and feedback."""
    print("---NODE: REWRITE RESUME---")
    resume_text = state.get("resume_text")
    jd_text = state.get("jd_text")
    gap_analysis = state.get("gap_analysis")
    market_research = state.get("market_research", {})
    feedback = state.get("feedback", "")

    augmented_gap_analysis = {**gap_analysis, "market_context": market_research}

    agent = RewriteAgent()
    return agent.rewrite(resume_text, jd_text, augmented_gap_analysis, feedback)


def verify_result_node(state: AgentState):
    """Verifies the optimized resume for hallucinations."""
    print("---NODE: VERIFY RESULT---")
    original_resume = state.get("resume_text")
    optimized_resume = state.get("optimized_resume")

    agent = VerificationAgent()
    result = agent.verify(original_resume, optimized_resume)

    verification_data = result["verification_result"]
    is_safe = verification_data.get("is_safe", False)
    fabrications = verification_data.get("fabrications", [])

    if not is_safe:
        feedback = f"The following fabrications were detected and must be removed or corrected: {', '.join(fabrications)}"
        retry_count = state.get("retry_count", 0) + 1
        return {
            "verification_result": verification_data,
            "feedback": feedback,
            "retry_count": retry_count,
        }
    else:
        return {
            "verification_result": verification_data,
            "feedback": "",
        }


def cv_evaluation_node(state: AgentState):
    """Evaluates the optimized CV and provides a score."""
    print("---NODE: CV EVALUATION---")
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_core.prompts import PromptTemplate
    from langchain_core.output_parsers import StrOutputParser
    from utils.prompts import CV_EVALUATION_PROMPT
    import os

    llm = ChatGoogleGenerativeAI(
        model="gemini-2.0-flash",
        temperature=0.3,
        google_api_key=os.getenv("GOOGLE_API_KEY"),
        max_retries=5,
    )

    prompt = PromptTemplate(
        template=CV_EVALUATION_PROMPT,
        input_variables=["resume_content", "jd_text"],
    )

    from utils.gemini_retry import gemini_retry

    # ...

    chain = prompt | llm | StrOutputParser()

    @gemini_retry(max_retries=5, initial_delay=2.0)
    def invoke_eval():
        return chain.invoke(
            {
                "resume_content": state.get("optimized_resume", ""),
                "jd_text": state.get("jd_text", ""),
            }
        )

    try:
        evaluation = invoke_eval()
        return {"cv_evaluation": evaluation}
    except Exception as e:
        return {"cv_evaluation": f"Evaluation failed: {str(e)}"}


def interview_prep_node(state: AgentState):
    """Generates interview questions based on the optimized resume and JD."""
    print("---NODE: INTERVIEW PREPARATION---")
    jd_analysis = state.get("jd_analysis", {})
    job_title = jd_analysis.get("job_title", "Candidate")
    skills = ", ".join(jd_analysis.get("required_skills", []))
    resume_text = state.get("optimized_resume", "")[:1000]

    questions = generate_interview_questions.invoke(
        {"job_title": job_title, "skills": skills, "resume_summary": resume_text}
    )

    return {"interview_questions": questions}


# ──────────── Conditional Edge ────────────


def check_verification(state: AgentState):
    print("---CHECK: VERIFICATION---")
    verification_result = state.get("verification_result", {})
    is_safe = verification_result.get("is_safe", False)
    retry_count = state.get("retry_count", 0)

    if is_safe:
        return "end"
    if retry_count > 3:
        print("---WARN: MAX RETRIES REACHED---")
        return "end"
    return "rewrite"


# ──────────── Build the Graph ────────────

workflow = StateGraph(AgentState)

# Add Nodes
workflow.add_node("parse_resume", parse_resume_node)
workflow.add_node("analyze_jd", analyze_jd_node)
workflow.add_node("perform_market_research", market_research_node)
workflow.add_node("analyze_gap", analyze_gap_node)
workflow.add_node("rewrite_resume", rewrite_resume_node)
workflow.add_node("verify_result", verify_result_node)
workflow.add_node("evaluate_cv", cv_evaluation_node)
workflow.add_node("interview_prep", interview_prep_node)

# Set Entry Point
workflow.set_entry_point("parse_resume")

# Add Edges
workflow.add_edge("parse_resume", "analyze_jd")
workflow.add_edge("analyze_jd", "perform_market_research")
workflow.add_edge("perform_market_research", "analyze_gap")
workflow.add_edge("analyze_gap", "rewrite_resume")
workflow.add_edge("rewrite_resume", "verify_result")

# Conditional Edge
workflow.add_conditional_edges(
    "verify_result",
    check_verification,
    {
        "end": "evaluate_cv",
        "rewrite": "rewrite_resume",
    },
)

workflow.add_edge("evaluate_cv", "interview_prep")
workflow.add_edge("interview_prep", END)

# Compile the Graph
app = workflow.compile()
