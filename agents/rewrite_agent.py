from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.output_parsers import StrOutputParser
from utils.prompts import REWRITE_PROMPT
from utils.logger import setup_logger
import yaml
import os
from typing import Dict, Any

logger = setup_logger(__name__)


class RewriteAgent:
    def __init__(self, config_path="configs/config.yaml"):
        if isinstance(config_path, str):
            with open(config_path, "r") as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = config_path

        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            temperature=0.7,
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            max_retries=5,
        )

    def rewrite(
        self,
        resume_content: str,
        jd_content: str,
        gap_analysis: dict,
        feedback: str = "",
    ) -> Dict[str, Any]:
        """
        Rewrites the resume. Accepts optional feedback from the Verification Agent.
        """
        logger.info("Starting Resume Rewrite...")

        final_prompt_template = REWRITE_PROMPT
        if feedback:
            final_prompt_template += f"\n\nIMPORTANT: The previous rewrite was rejected. Please fix the following issues:\n{feedback}"

        prompt = PromptTemplate(
            template=final_prompt_template,
            input_variables=["resume_content", "jd_content", "gap_analysis"],
        )

        from utils.gemini_retry import gemini_retry

        chain = prompt | self.llm | StrOutputParser()

        @gemini_retry(
            max_retries=5, initial_delay=4.0
        )  # Higher delay for heavy generation
        def invoke_chain():
            return chain.invoke(
                {
                    "resume_content": resume_content,
                    "jd_content": jd_content,
                    "gap_analysis": str(gap_analysis),
                }
            )

        try:
            result = invoke_chain()
            logger.info("Rewrite complete.")
            return {"optimized_resume": result}
        except Exception as e:
            logger.error(f"Error in Rewrite: {e}")
            raise e
