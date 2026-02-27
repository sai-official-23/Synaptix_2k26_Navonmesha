"""
SkillMatchX – Pydantic Request/Response Models
"""
from pydantic import BaseModel, EmailStr
from typing import List, Optional
from datetime import datetime


# ── Auth ──────────────────────────────────────────────────────────────────────

class SignupRequest(BaseModel):
    email: str
    password: str
    role: str = "candidate"          # candidate | recruiter
    name: Optional[str] = None
    institution: Optional[str] = None


class LoginRequest(BaseModel):
    email: str
    password: str
    role: str = "candidate"


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    role: str
    message: str


# ── Candidate Bio ─────────────────────────────────────────────────────────────

class BioRequest(BaseModel):
    first_name: str
    last_name: str
    institution: str
    programme: Optional[str] = None
    grad_year: Optional[str] = None
    cgpa: Optional[float] = None
    domain: str
    specialization: Optional[str] = None
    career_objective: Optional[str] = None
    skills: List[str] = []
    languages: List[str] = []
    github_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    portfolio_url: Optional[str] = None


class BioResponse(BaseModel):
    message: str
    user_id: int
    skill_score: float
    matched_keywords: List[str]


# ── Projects ──────────────────────────────────────────────────────────────────

class ProjectRequest(BaseModel):
    title: str
    project_type: Optional[str] = None
    description: str
    technologies: List[str] = []
    role: Optional[str] = None
    outcomes: Optional[str] = None
    duration: Optional[str] = None
    complexity: Optional[str] = None
    github_url: Optional[str] = None
    demo_url: Optional[str] = None


class ProjectsSubmitRequest(BaseModel):
    user_id: int
    projects: List[ProjectRequest]


class ProjectAIAnalysis(BaseModel):
    title: str
    depth_score: float
    impact_score: float
    complexity_score: float
    overall_project_score: float
    ai_summary: str


class ProjectsResponse(BaseModel):
    message: str
    analyses: List[ProjectAIAnalysis]
    overall_project_score: float


# ── Evaluation ────────────────────────────────────────────────────────────────

class AnswerItem(BaseModel):
    question_index: int
    selected_option: int    # 0-3
    correct_option: int     # 0-3
    domain: str


class EvaluationSubmitRequest(BaseModel):
    user_id: int
    answers: List[AnswerItem]
    time_taken_secs: int
    tab_violations: int = 0


class EvaluationResponse(BaseModel):
    message: str
    correct: int
    total: int
    score: float
    domain_breakdown: dict
    integrity_flag: bool


# ── Rankings ──────────────────────────────────────────────────────────────────

class CandidateRankCard(BaseModel):
    rank: int
    user_id: int
    name: str
    institution: str
    domain: str
    grad_year: Optional[str]
    overall_score: float
    skill_score: float
    project_score: float
    evaluation_score: float
    cultural_fit_score: float
    top_skills: List[str]
    skill_gaps: List[str]
    ai_reasoning: str
    improvement_suggestions: List[str]


class RankingsResponse(BaseModel):
    total_candidates: int
    avg_score: float
    ai_confidence: float
    rankings: List[CandidateRankCard]


# ── AI Analyze ────────────────────────────────────────────────────────────────

class SkillAnalysisRequest(BaseModel):
    user_id: int
    role_requirements: List[str]


class SkillAnalysisResponse(BaseModel):
    matched_skills: List[str]
    missing_skills: List[str]
    match_percentage: float
    suggestions: List[str]
