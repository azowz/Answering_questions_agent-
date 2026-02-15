import os
import pdfplumber
import docx
from typing import Optional
import logging
from utils.logger import setup_logger
from langchain_core.tools import tool

logger = setup_logger(__name__)


class ResumeParser:
    def __init__(self):
        pass

    @tool("parse_resume")
    def parse_resume_tool(file_path: str) -> str:
        """
        Parses a resume file (PDF, DOCX, TXT) and returns the extracted text.
        Args:
            file_path (str): The absolute path to the resume file.
        Returns:
            str: The extracted text content from the resume.
        """
        if not os.path.exists(file_path):
            logger.error(f"File not found: {file_path}")
            raise FileNotFoundError(f"File not found: {file_path}")

        ext = os.path.splitext(file_path)[1].lower()
        parser = ResumeParser()

        try:
            if ext == ".pdf":
                return parser._parse_pdf(file_path)
            elif ext == ".docx":
                return parser._parse_docx(file_path)
            elif ext == ".txt":
                return parser._parse_txt(file_path)
            else:
                logger.error(f"Unsupported file format: {ext}")
                raise ValueError(f"Unsupported file format: {ext}")
        except Exception as e:
            logger.error(f"Error parsing file {file_path}: {e}")
            raise e

    def _parse_pdf(self, file_path: str) -> str:
        text = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text += page.extract_text() + "\n"
        return text

    def _parse_docx(self, file_path: str) -> str:
        doc = docx.Document(file_path)
        return "\n".join([para.text for para in doc.paragraphs])

    def _parse_txt(self, file_path: str) -> str:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
