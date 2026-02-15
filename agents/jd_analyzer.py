import os
from typing import Dict, Any
from utils.schemas import JDAnalysisSchema
from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.output_parsers import PydanticOutputParser
from utils.logger import setup_logger
import yaml

logger = setup_logger(__name__)


class JDAnalyzer:
    def __init__(self, config_path="configs/config.yaml"):
        if isinstance(config_path, str):
            with open(config_path, "r") as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = config_path

        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            temperature=0.0,
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            max_retries=5,
        )
        self.parser = PydanticOutputParser(pydantic_object=JDAnalysisSchema)

    def analyze(self, jd_text: str) -> Dict[str, Any]:
        """
        Analyzes a Job Description text and extracts structured data.
        Returns a dictionary matching the AgentState 'jd_analysis' field.
        """
        logger.info("Analyzing Job Description...")

        prompt = PromptTemplate(
            template="""
            You are an expert technical recruiter with deep knowledge of industry standards.
            Analyze the following Job Description thoroughly and extract ALL key requirements.
            
            Job Description:
            {jd_text}
            
            Extract and return a JSON object with the following keys:
            - job_title: The exact title of the role
            - required_skills: List of ALL mandatory technical and soft skills mentioned
            - preferred_skills: List of nice-to-have or bonus skills
            - responsibilities: List of key duties and responsibilities
            - keywords: List of important ATS keywords (include variations and synonyms)
            
            Be thorough — missing a keyword can hurt ATS scoring.
            
            {format_instructions}
            """,
            input_variables=["jd_text"],
            partial_variables={
                "format_instructions": self.parser.get_format_instructions()
            },
        )

        from utils.gemini_retry import gemini_retry

        chain = prompt | self.llm | self.parser

        @gemini_retry(max_retries=5, initial_delay=2.0)
        def invoke_chain():
            return chain.invoke({"jd_text": jd_text})

        try:
            result: JDAnalysisSchema = invoke_chain()
            logger.info("JD Analysis complete.")
            return {"jd_analysis": result.model_dump()}
        except Exception as e:
            logger.error(f"Error analyzing JD: {e}")
            raise e
