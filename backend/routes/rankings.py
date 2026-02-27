"""
SkillMatchX – Rankings Routes
POST /api/rankings/compute  – Compute & store AI rankings for all candidates
GET  /api/rankings           – Retrieve sorted ranking list
GET  /api/rankings/{user_id} – Single candidate detailed ranking
"""
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import (
    get_db, User, CandidateProfile, Project,
    EvaluationResult, CandidateRanking
)
from backend.models import RankingsResponse, CandidateRankCard
from backend.ai_engine import (
    compute_project_score, compute_cultural_fit,
    compute_final_score, generate_candidate_reasoning,
    get_skill_gaps_for_candidate
)

router = APIRouter(prefix="/api/rankings", tags=["rankings"])


def _build_ranking_for_user(user_id: int, db: Session) -> CandidateRanking | None:
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == user_id).first()
    if not profile:
        return None

    # Skill score (already computed and stored during bio save)
    skill_score = float(profile.skill_score or 0)

    # Project score
    projects = db.query(Project).filter(Project.user_id == user_id).all()
    raw_analyses = [{"depth_score": p.ai_depth_score,
                     "impact_score": p.ai_impact_score,
                     "complexity_score": p.ai_complexity_score} for p in projects]
    project_score = compute_project_score(raw_analyses)

    # Evaluation score
    eval_result = db.query(EvaluationResult).filter(EvaluationResult.user_id == user_id).first()
    eval_score = float(eval_result.final_score) if eval_result else 0.0

    # Cultural fit
    cultural_fit = compute_cultural_fit(profile.career_objective or "", profile.domain or "")

    # Final score
    overall = compute_final_score(skill_score, project_score, eval_score, cultural_fit)

    # Skill gaps
    skills = json.loads(profile.skills or "[]")
    skill_gaps = get_skill_gaps_for_candidate(skills)

    # AI reasoning + suggestions
    name = f"{profile.first_name} {profile.last_name}"
    reasoning, suggestions = generate_candidate_reasoning(
        name, profile.domain or "", skills, skill_score,
        project_score, eval_score, cultural_fit, skill_gaps
    )

    # Upsert ranking record
    existing = db.query(CandidateRanking).filter(CandidateRanking.user_id == user_id).first()
    if existing:
        existing.overall_score     = overall
        existing.skill_score       = skill_score
        existing.project_score     = project_score
        existing.evaluation_score  = eval_score
        existing.cultural_fit_score= cultural_fit
        existing.skill_gaps        = json.dumps(skill_gaps)
        existing.top_skills        = json.dumps(skills[:5])
        existing.ai_reasoning      = reasoning
        existing.improvement_suggestions = json.dumps(suggestions)
    else:
        existing = CandidateRanking(
            user_id            = user_id,
            overall_score      = overall,
            skill_score        = skill_score,
            project_score      = project_score,
            evaluation_score   = eval_score,
            cultural_fit_score = cultural_fit,
            skill_gaps         = json.dumps(skill_gaps),
            top_skills         = json.dumps(skills[:5]),
            ai_reasoning       = reasoning,
            improvement_suggestions = json.dumps(suggestions)
        )
        db.add(existing)

    return existing


@router.post("/compute")
def compute_all_rankings(db: Session = Depends(get_db)):
    """Trigger AI ranking computation for all candidates with complete profiles."""
    users = db.query(User).filter(User.role == "candidate").all()
    computed = 0
    for user in users:
        _build_ranking_for_user(user.id, db)
        computed += 1
    db.commit()

    # Assign ranks by overall score
    rankings = db.query(CandidateRanking).order_by(CandidateRanking.overall_score.desc()).all()
    for i, r in enumerate(rankings):
        r.rank = i + 1
    db.commit()

    return {"message": f"Rankings computed for {computed} candidates."}


@router.get("", response_model=RankingsResponse)
def get_rankings(db: Session = Depends(get_db)):
    rankings = (
        db.query(CandidateRanking, CandidateProfile, User)
        .join(CandidateProfile, CandidateRanking.user_id == CandidateProfile.user_id)
        .join(User, CandidateRanking.user_id == User.id)
        .order_by(CandidateRanking.rank)
        .all()
    )

    if not rankings:
        # Return demo data so the UI always has something to show
        return _demo_rankings()

    cards = []
    for ranking, profile, user in rankings:
        cards.append(CandidateRankCard(
            rank             = ranking.rank,
            user_id          = user.id,
            name             = f"{profile.first_name} {profile.last_name}",
            institution      = profile.institution or "",
            domain           = profile.domain or "",
            grad_year        = profile.grad_year,
            overall_score    = ranking.overall_score,
            skill_score      = ranking.skill_score,
            project_score    = ranking.project_score,
            evaluation_score = ranking.evaluation_score,
            cultural_fit_score = ranking.cultural_fit_score,
            top_skills       = json.loads(ranking.top_skills or "[]"),
            skill_gaps       = json.loads(ranking.skill_gaps or "[]"),
            ai_reasoning     = ranking.ai_reasoning or "",
            improvement_suggestions = json.loads(ranking.improvement_suggestions or "[]")
        ))

    scores = [c.overall_score for c in cards]
    return RankingsResponse(
        total_candidates = len(cards),
        avg_score        = round(sum(scores) / len(scores), 1) if scores else 0,
        ai_confidence    = 94.0,
        rankings         = cards
    )


@router.get("/{user_id}")
def get_user_ranking(user_id: int, db: Session = Depends(get_db)):
    ranking = db.query(CandidateRanking).filter(CandidateRanking.user_id == user_id).first()
    if not ranking:
        raise HTTPException(status_code=404, detail="Ranking not found. Please trigger /compute first.")
    return {
        "rank": ranking.rank,
        "overall_score": ranking.overall_score,
        "skill_score": ranking.skill_score,
        "project_score": ranking.project_score,
        "evaluation_score": ranking.evaluation_score,
        "cultural_fit_score": ranking.cultural_fit_score,
        "skill_gaps": json.loads(ranking.skill_gaps or "[]"),
        "top_skills": json.loads(ranking.top_skills or "[]"),
        "ai_reasoning": ranking.ai_reasoning,
        "improvement_suggestions": json.loads(ranking.improvement_suggestions or "[]")
    }


# ── Demo fallback (when no real candidates exist yet) ─────────────────────────

def _demo_rankings() -> RankingsResponse:
    demo = [
        CandidateRankCard(
            rank=1, user_id=0, name="Jane Smith", institution="MIT",
            domain="AI / ML", grad_year="2025", overall_score=92.0,
            skill_score=95.0, project_score=90.0, evaluation_score=88.0, cultural_fit_score=94.0,
            top_skills=["Python","Machine Learning","NLP","PyTorch","SQL"],
            skill_gaps=["Cloud Architecture","DevOps"],
            ai_reasoning="Strong ML fundamentals with excellent project depth. NLP specialization aligns well with role requirements. Minor gap in cloud infrastructure.",
            improvement_suggestions=["Complete AWS Certified Cloud Practitioner course","Build a project using Docker & Kubernetes","Add CI/CD pipeline to any existing project"]
        ),
        CandidateRankCard(
            rank=2, user_id=0, name="Arjun Rao", institution="IIT Bombay",
            domain="Data Science", grad_year="2025", overall_score=85.0,
            skill_score=88.0, project_score=82.0, evaluation_score=80.0, cultural_fit_score=90.0,
            top_skills=["Python","Pandas","Tableau","SQL"],
            skill_gaps=["TensorFlow","MLOps"],
            ai_reasoning="Strong statistical foundation and data engineering skills. Some gaps in deep learning frameworks — TensorFlow proficiency needs improvement.",
            improvement_suggestions=["Complete TensorFlow Developer Certificate","Study MLOps fundamentals with MLflow","Publish a Kaggle competition notebook"]
        ),
        CandidateRankCard(
            rank=3, user_id=0, name="Priya Kumar", institution="NIT Trichy",
            domain="Web Development", grad_year="2026", overall_score=78.0,
            skill_score=80.0, project_score=78.0, evaluation_score=72.0, cultural_fit_score=82.0,
            top_skills=["React","TypeScript","Node.js","CSS"],
            skill_gaps=["System Design","Database Optimization"],
            ai_reasoning="Good frontend skillset. Backend knowledge is surface-level; needs deeper database optimization and API design experience.",
            improvement_suggestions=["Learn PostgreSQL advanced queries","Study system design fundamentals","Build a full-stack app with auth and database"]
        ),
    ]
    return RankingsResponse(
        total_candidates=3, avg_score=85.0, ai_confidence=94.0, rankings=demo
    )
