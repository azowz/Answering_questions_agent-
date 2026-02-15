from langchain_core.tools import tool
import random


@tool("estimate_salary")
def estimate_salary(job_title: str, location: str = "Remote") -> str:
    """
    Estimates the salary range for a given job title and location.

    Args:
        job_title (str): The title of the job (e.g. "Senior Python Developer").
        location (str): The location of the job (default "Remote").

    Returns:
        str: Estimated salary range.
    """
    # Simulated database of base salaries
    base_salaries = {
        "junior": 60000,
        "mid": 90000,
        "senior": 130000,
        "lead": 160000,
        "manager": 150000,
        "director": 200000,
        "intern": 30000,
    }

    title_lower = job_title.lower()
    base = 90000  # default

    for level, salary in base_salaries.items():
        if level in title_lower:
            base = salary
            break

    # Adjust for tech keywords (simulated)
    if "ai" in title_lower or "machine learning" in title_lower:
        base += 20000
    if "python" in title_lower:
        base += 5000

    min_salary = base - 10000
    max_salary = base + 20000

    return f"Estimated Salary for '{job_title}' in '{location}': ${min_salary:,} - ${max_salary:,} per year."
