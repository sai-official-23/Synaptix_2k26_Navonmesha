"""
SkillMatchX – Candidate Bio & Profile Routes
POST /api/candidates/bio  – Save/update profile, compute skill score
GET  /api/candidates/{user_id}/profile – Retrieve profile
"""
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db, CandidateProfile, User
from backend.models import BioRequest, BioResponse
from backend.ai_engine import compute_skill_score

router = APIRouter(prefix="/api/candidates", tags=["candidates"])


@router.post("/bio", response_model=BioResponse)
def save_bio(req: BioRequest, user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    # Compute AI skill score
    all_skills = req.skills + req.languages
    skill_score, matched_keywords = compute_skill_score(all_skills, req.domain)

    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == user_id).first()
    if profile:
        # Update existing
        profile.first_name       = req.first_name
        profile.last_name        = req.last_name
        profile.institution      = req.institution
        profile.programme        = req.programme
        profile.grad_year        = req.grad_year
        profile.cgpa             = req.cgpa
        profile.domain           = req.domain
        profile.specialization   = req.specialization
        profile.career_objective = req.career_objective
        profile.skills           = json.dumps(req.skills)
        profile.languages        = json.dumps(req.languages)
        profile.github_url       = req.github_url
        profile.linkedin_url     = req.linkedin_url
        profile.portfolio_url    = req.portfolio_url
        profile.skill_score      = skill_score
    else:
        profile = CandidateProfile(
            user_id          = user_id,
            first_name       = req.first_name,
            last_name        = req.last_name,
            institution      = req.institution,
            programme        = req.programme,
            grad_year        = req.grad_year,
            cgpa             = req.cgpa,
            domain           = req.domain,
            specialization   = req.specialization,
            career_objective = req.career_objective,
            skills           = json.dumps(req.skills),
            languages        = json.dumps(req.languages),
            github_url       = req.github_url,
            linkedin_url     = req.linkedin_url,
            portfolio_url    = req.portfolio_url,
            skill_score      = skill_score
        )
        db.add(profile)

    db.commit()

    return BioResponse(
        message="Profile saved successfully.",
        user_id=user_id,
        skill_score=skill_score,
        matched_keywords=matched_keywords
    )


@router.get("/{user_id}/profile")
def get_profile(user_id: int, db: Session = Depends(get_db)):
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found.")
    return {
        "user_id": user_id,
        "name": f"{profile.first_name} {profile.last_name}",
        "institution": profile.institution,
        "domain": profile.domain,
        "specialization": profile.specialization,
        "grad_year": profile.grad_year,
        "skills": json.loads(profile.skills or "[]"),
        "languages": json.loads(profile.languages or "[]"),
        "skill_score": profile.skill_score,
        "github_url": profile.github_url,
        "linkedin_url": profile.linkedin_url,
    }
