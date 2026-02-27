"""
SkillMatchX – Project Submission Routes
POST /api/projects/submit  – Submit projects; Gemini analyzes each
GET  /api/projects/{user_id} – Retrieve projects with AI scores
"""
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db, Project, User
from backend.models import ProjectsSubmitRequest, ProjectsResponse, ProjectAIAnalysis
from backend.ai_engine import analyze_project, compute_project_score

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("/submit", response_model=ProjectsResponse)
def submit_projects(req: ProjectsSubmitRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == req.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    # Remove existing projects for this user
    db.query(Project).filter(Project.user_id == req.user_id).delete()

    analyses = []
    raw_analyses = []

    for proj in req.projects:
        # Call Gemini AI to analyze project
        ai = analyze_project(
            title       = proj.title,
            description = proj.description,
            technologies= proj.technologies,
            outcomes    = proj.outcomes or "",
            complexity  = proj.complexity or ""
        )

        depth    = float(ai.get("depth_score", 50))
        impact   = float(ai.get("impact_score", 50))
        compl    = float(ai.get("complexity_score", 50))
        summary  = ai.get("ai_summary", "No summary available.")
        overall  = round(depth * 0.40 + impact * 0.35 + compl * 0.25, 1)

        raw_analyses.append({"depth_score": depth, "impact_score": impact, "complexity_score": compl})

        db_proj = Project(
            user_id            = req.user_id,
            title              = proj.title,
            project_type       = proj.project_type,
            description        = proj.description,
            technologies       = json.dumps(proj.technologies),
            role               = proj.role,
            outcomes           = proj.outcomes,
            duration           = proj.duration,
            complexity         = proj.complexity,
            github_url         = proj.github_url,
            demo_url           = proj.demo_url,
            ai_depth_score     = depth,
            ai_impact_score    = impact,
            ai_complexity_score= compl,
            ai_summary         = summary
        )
        db.add(db_proj)

        analyses.append(ProjectAIAnalysis(
            title                = proj.title,
            depth_score          = depth,
            impact_score         = impact,
            complexity_score     = compl,
            overall_project_score= overall,
            ai_summary           = summary
        ))

    db.commit()
    overall_score = compute_project_score(raw_analyses)

    return ProjectsResponse(
        message=f"Analyzed {len(analyses)} project(s) successfully.",
        analyses=analyses,
        overall_project_score=overall_score
    )


@router.get("/{user_id}")
def get_projects(user_id: int, db: Session = Depends(get_db)):
    projects = db.query(Project).filter(Project.user_id == user_id).all()
    return [{
        "id": p.id,
        "title": p.title,
        "technologies": json.loads(p.technologies or "[]"),
        "ai_depth_score": p.ai_depth_score,
        "ai_impact_score": p.ai_impact_score,
        "ai_complexity_score": p.ai_complexity_score,
        "ai_summary": p.ai_summary,
    } for p in projects]
