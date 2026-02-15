from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv
import os

load_dotenv()


@tool("generate_interview_questions")
def generate_interview_questions(
    job_title: str, skills: str, resume_summary: str
) -> str:
    """
    Generates potential interview questions based on the job title, skills, and resume summary.
    """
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
                    "You are an expert technical recruiter preparing an interview.",
                ),
                (
                    "user",
                    """
            Generate 5 behavioral and 5 technical interview questions for a candidate applying for the role of '{job_title}'.
            
            Required Skills: {skills}
            Candidate Summary: {resume_summary}
            
            Format as a clean markdown list with two sections: Behavioral and Technical.
            """,
                ),
            ]
        )

        from utils.gemini_retry import gemini_retry

        chain = prompt | llm

        @gemini_retry(max_retries=5, initial_delay=2.0)
        def invoke_chain():
            return chain.invoke(
                {
                    "job_title": job_title,
                    "skills": skills,
                    "resume_summary": resume_summary,
                }
            )

        result = invoke_chain()

        return result.content
    except Exception as e:
        return f"Error generating interview questions: {str(e)}"
