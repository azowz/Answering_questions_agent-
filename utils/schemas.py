from pydantic import BaseModel, Field
from typing import List, Optional

class Experience(BaseModel):
    title: str = Field(description="Job title")
    company: str = Field(description="Company name")
    start_date: str = Field(description="Start date of employment")
    end_date: Optional[str] = Field(description="End date of employment or 'Present'")
    description: List[str] = Field(description="List of responsibilities and achievements")

class Education(BaseModel):
    degree: str = Field(description="Degree obtained")
    school: str = Field(description="School/University name")
    year: str = Field(description="Year of graduation")

class Project(BaseModel):
    name: str = Field(description="Project name")
    description: str = Field(description="Project description")
    technologies: List[str] = Field(description="List of technologies used")

class ResumeSchema(BaseModel):
    name: Optional[str] = Field(description="Candidate's name")
    email: Optional[str] = Field(description="Candidate's email")
    phone: Optional[str] = Field(description="Candidate's phone number")
    summary: Optional[str] = Field(description="Professional summary")
    skills: List[str] = Field(description="List of technical and soft skills")
    experience: List[Experience] = Field(description="Work experience history")
    education: List[Education] = Field(description="Educational background")
    projects: List[Project] = Field(description="List of projects")

class JDAnalysisSchema(BaseModel):
    job_title: str = Field(description="Job title from JD")
    required_skills: List[str] = Field(description="Must-have skills")
    preferred_skills: List[str] = Field(description="Nice-to-have skills")
    responsibilities: List[str] = Field(description="Key responsibilities")
    keywords: List[str] = Field(description="ATS keywords")

class GapAnalysisSchema(BaseModel):
    missing_skills: List[str] = Field(description="Skills in JD but not in Resume")
    weak_sections: List[str] = Field(description="Sections that need improvement")
    alignment_score: float = Field(description="Initial alignment score (0-100)")

class OptimizationPlanSchema(BaseModel):
    target_role: str
    focus_areas: List[str]
    suggested_keywords: List[str]
