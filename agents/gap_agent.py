from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.output_parsers import PydanticOutputParser
from utils.schemas import GapAnalysisSchema
from utils.prompts import GAP_ANALYSIS_PROMPT
from utils.logger import setup_logger
import yaml
import os
from typing import Dict, Any

logger = setup_logger(__name__)


class GapAgent:
    def __init__(self, config_path="configs/config.yaml"):
        if isinstance(config_path, str):
            with open(config_path, "r") as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = config_path

        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            temperature=0.2,
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            max_retries=5,
        )
        self.parser = PydanticOutputParser(pydantic_object=GapAnalysisSchema)

    def analyze(self, resume_content: str, jd_content: str) -> Dict[str, Any]:
        logger.info("Starting Gap Analysis...")

        prompt = PromptTemplate(
            template=GAP_ANALYSIS_PROMPT + "\n{format_instructions}",
            input_variables=["resume_content", "jd_content"],
            partial_variables={
                "format_instructions": self.parser.get_format_instructions()
            },
        )

        from utils.gemini_retry import gemini_retry

        chain = prompt | self.llm | self.parser

        @gemini_retry(max_retries=5, initial_delay=2.0)
        def invoke_chain():
            return chain.invoke(
                {"resume_content": resume_content, "jd_content": jd_content}
            )

        try:
            result: GapAnalysisSchema = invoke_chain()
            logger.info("Gap Analysis complete.")
            return {"gap_analysis": result.model_dump()}
        except Exception as e:
            logger.error(f"Error in Gap Analysis: {e}")
            raise e
