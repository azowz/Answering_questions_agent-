import difflib
import logging
from utils.logger import setup_logger

logger = setup_logger(__name__)


class ScoringAgent:
    def __init__(self):
        pass

    def calculate_score(self, resume_text: str, jd_keywords: list) -> float:
        """
        Calculates a simple keyword match score.
        """
        resume_lower = resume_text.lower()
        matches = [kw for kw in jd_keywords if kw.lower() in resume_lower]
        if not jd_keywords:
            return 0.0
        score = (len(matches) / len(jd_keywords)) * 100
        logger.info(f"Keyword Score: {score}% ({len(matches)}/{len(jd_keywords)})")
        return round(score, 2)

    def generate_diff(self, original_text: str, optimized_text: str) -> str:
        """
        Generates a HTML diff of the changes.
        """
        d = difflib.HtmlDiff()
        # Wrap in a div for Streamlit to render somewhat correctly or use st.components.v1.html
        return d.make_file(original_text.splitlines(), optimized_text.splitlines())
