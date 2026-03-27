from __future__ import annotations

from pydantic import BaseModel, Field


class AnalyzeTextRequest(BaseModel):
    skills: str = Field(..., description="Comma-separated skills, resume summary, or profile text.")


class StatsResponse(BaseModel):
    total_jobs: int
    total_analyses: int


class CourseRecommendation(BaseModel):
    title: str
    provider: str
    url: str
    level: str


class JobMatch(BaseModel):
    title: str
    company: str
    location: str
    summary: str
    match_percentage: float
    matched_skills: list[str]
    missing_skills: list[str]
    required_skills: list[str]
    high_priority_skills: list[str]
    nice_to_have_skills: list[str]


class GapItem(BaseModel):
    skill: str
    category: str
    reason: str
    course: CourseRecommendation | None = None


class CareerPathStep(BaseModel):
    stage: str
    title: str
    focus: str
    milestones: list[str]
    outcome: str


class AnalysisResponse(BaseModel):
    extracted_skills: list[str]
    matches: list[JobMatch]
    gaps: list[GapItem]
    career_path: list[CareerPathStep]
