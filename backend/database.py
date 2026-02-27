"""
SkillMatchX – SQLite Database Setup
"""
from sqlalchemy import create_engine, Column, Integer, String, Float, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime

DATABASE_URL = "sqlite:///./skillmatchx.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ── ORM Models ────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"
    id             = Column(Integer, primary_key=True, index=True)
    email          = Column(String, unique=True, index=True, nullable=False)
    hashed_password= Column(String, nullable=False)
    role           = Column(String, default="candidate")   # candidate | recruiter
    created_at     = Column(DateTime, default=datetime.utcnow)

    profile        = relationship("CandidateProfile", back_populates="user", uselist=False)
    projects       = relationship("Project", back_populates="user")
    evaluation     = relationship("EvaluationResult", back_populates="user", uselist=False)
    ranking        = relationship("CandidateRanking", back_populates="user", uselist=False)


class CandidateProfile(Base):
    __tablename__ = "candidate_profiles"
    id             = Column(Integer, primary_key=True, index=True)
    user_id        = Column(Integer, ForeignKey("users.id"), unique=True)
    first_name     = Column(String)
    last_name      = Column(String)
    institution    = Column(String)
    programme      = Column(String)
    grad_year      = Column(String)
    cgpa           = Column(Float, nullable=True)
    domain         = Column(String)
    specialization = Column(String)
    career_objective = Column(Text)
    skills         = Column(Text)   # JSON list
    languages      = Column(Text)   # JSON list
    github_url     = Column(String)
    linkedin_url   = Column(String)
    portfolio_url  = Column(String)
    skill_score    = Column(Float, default=0.0)  # AI computed
    updated_at     = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user           = relationship("User", back_populates="profile")


class Project(Base):
    __tablename__ = "projects"
    id             = Column(Integer, primary_key=True, index=True)
    user_id        = Column(Integer, ForeignKey("users.id"))
    title          = Column(String)
    project_type   = Column(String)
    description    = Column(Text)
    technologies   = Column(Text)   # JSON list
    role           = Column(String)
    outcomes       = Column(Text)
    duration       = Column(String)
    complexity     = Column(String)
    github_url     = Column(String)
    demo_url       = Column(String)
    # AI scores
    ai_depth_score     = Column(Float, default=0.0)
    ai_impact_score    = Column(Float, default=0.0)
    ai_complexity_score= Column(Float, default=0.0)
    ai_summary         = Column(Text)
    created_at     = Column(DateTime, default=datetime.utcnow)

    user           = relationship("User", back_populates="projects")


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"
    id             = Column(Integer, primary_key=True, index=True)
    user_id        = Column(Integer, ForeignKey("users.id"), unique=True)
    total_questions= Column(Integer, default=15)
    correct_answers= Column(Integer, default=0)
    domain_scores  = Column(Text)   # JSON {domain: score}
    time_taken_secs= Column(Integer)
    tab_violations = Column(Integer, default=0)
    final_score    = Column(Float, default=0.0)   # 0-100
    submitted_at   = Column(DateTime, default=datetime.utcnow)

    user           = relationship("User", back_populates="evaluation")


class CandidateRanking(Base):
    __tablename__ = "candidate_rankings"
    id                = Column(Integer, primary_key=True, index=True)
    user_id           = Column(Integer, ForeignKey("users.id"), unique=True)
    rank              = Column(Integer, default=0)
    overall_score     = Column(Float, default=0.0)
    skill_score       = Column(Float, default=0.0)
    project_score     = Column(Float, default=0.0)
    evaluation_score  = Column(Float, default=0.0)
    cultural_fit_score= Column(Float, default=0.0)
    skill_gaps        = Column(Text)    # JSON list
    top_skills        = Column(Text)    # JSON list
    ai_reasoning      = Column(Text)
    improvement_suggestions = Column(Text)  # JSON list
    computed_at       = Column(DateTime, default=datetime.utcnow)

    user              = relationship("User", back_populates="ranking")


# ── Helpers ───────────────────────────────────────────────────────────────────

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    Base.metadata.create_all(bind=engine)
