from langchain_core.tools import tool
import json
import os
from typing import Dict, Any

# Load skills database
SKILLS_DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "skills_db.json")


def load_skills_db() -> Dict[str, str]:
    if not os.path.exists(SKILLS_DB_PATH):
        return {}
    with open(SKILLS_DB_PATH, "r") as f:
        return json.load(f)


@tool("retrieve_skill_definition")
def retrieve_skill_definition(skill_name: str) -> str:
    """
    Retrieves the definition of a technical skill from the local knowledge base.
    Useful for understanding specific technologies mentioned in Job Descriptions.

    Args:
        skill_name (str): The name of the skill to look up (e.g. "React", "Docker").

    Returns:
        str: The definition of the skill, or a not found message.
    """
    skills_db = load_skills_db()

    # Simple case-insensitive exact match for now, could be fuzzy later
    for skill, definition in skills_db.items():
        if skill.lower() == skill_name.lower():
            return f"{skill}: {definition}"

    return f"Definition for '{skill_name}' not found in local database."
