from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from typing import List, Dict, Any
from utils.prompts import VERIFICATION_PROMPT
from utils.logger import setup_logger
import yaml
import os

logger = setup_logger(__name__)


class VerificationResult(BaseModel):
    is_safe: bool = Field(description="False if hallucinations detected")
    fabrications: List[str] = Field(description="List of detected fabrications")


class VerificationAgent:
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
        self.parser = PydanticOutputParser(pydantic_object=VerificationResult)

    def verify(self, original_resume: str, optimized_resume: str) -> Dict[str, Any]:
        logger.info("Starting Verification...")

        prompt = PromptTemplate(
            template=VERIFICATION_PROMPT + "\n{format_instructions}",
            input_variables=["original_resume", "optimized_resume"],
            partial_variables={
                "format_instructions": self.parser.get_format_instructions()
            },
        )

        from utils.gemini_retry import gemini_retry

        chain = prompt | self.llm | self.parser

        @gemini_retry(max_retries=5, initial_delay=2.0)
        def invoke_chain():
            return chain.invoke(
                {
                    "original_resume": original_resume,
                    "optimized_resume": optimized_resume,
                }
            )

        try:
            result: VerificationResult = invoke_chain()
            if not result.is_safe:
                logger.warning(f"Fabrications detected: {result.fabrications}")
            else:
                logger.info("Verification passed: No fabrications detected.")
            return {"verification_result": result.model_dump()}
        except Exception as e:
            logger.error(f"Error in Verification: {e}")
            raise e
