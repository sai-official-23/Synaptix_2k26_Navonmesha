"""
SkillMatchX – Evaluation Submission Routes
POST /api/evaluation/submit  – Submit answers, compute score with integrity check
GET  /api/evaluation/{user_id} – Get evaluation result
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import json

from backend.database import get_db, EvaluationResult, User
from backend.models import EvaluationSubmitRequest, EvaluationResponse
from backend.ai_engine import compute_evaluation_score

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


@router.post("/submit", response_model=EvaluationResponse)
def submit_evaluation(req: EvaluationSubmitRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == req.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    answers_raw = [a.model_dump() for a in req.answers]
    final_score, domain_breakdown = compute_evaluation_score(
        answers_raw, req.time_taken_secs, req.tab_violations
    )

    correct = sum(1 for a in req.answers if a.selected_option == a.correct_option)
    total   = len(req.answers)

    # Integrity flag: >2 violations = flagged
    integrity_flag = req.tab_violations >= 3

    # Save to DB
    existing = db.query(EvaluationResult).filter(EvaluationResult.user_id == req.user_id).first()
    if existing:
        existing.correct_answers = correct
        existing.total_questions = total
        existing.domain_scores   = json.dumps(domain_breakdown)
        existing.time_taken_secs = req.time_taken_secs
        existing.tab_violations  = req.tab_violations
        existing.final_score     = final_score
    else:
        result = EvaluationResult(
            user_id        = req.user_id,
            total_questions= total,
            correct_answers= correct,
            domain_scores  = json.dumps(domain_breakdown),
            time_taken_secs= req.time_taken_secs,
            tab_violations = req.tab_violations,
            final_score    = final_score
        )
        db.add(result)

    db.commit()

    return EvaluationResponse(
        message=(
            "Evaluation submitted. ⚠ Integrity flag raised — proctor notified."
            if integrity_flag else "Evaluation submitted successfully."
        ),
        correct=correct,
        total=total,
        score=final_score,
        domain_breakdown=domain_breakdown,
        integrity_flag=integrity_flag
    )


@router.get("/{user_id}")
def get_evaluation(user_id: int, db: Session = Depends(get_db)):
    result = db.query(EvaluationResult).filter(EvaluationResult.user_id == user_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="Evaluation not found.")
    return {
        "user_id": user_id,
        "score": result.final_score,
        "correct": result.correct_answers,
        "total": result.total_questions,
        "domain_scores": json.loads(result.domain_scores or "{}"),
        "tab_violations": result.tab_violations,
        "integrity_flag": result.tab_violations >= 3
    }
