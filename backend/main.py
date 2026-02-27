"""
SkillMatchX – FastAPI Main Application
Run with: uvicorn backend.main:app --reload --port 8000
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.database import create_tables
from backend.routes import auth, candidates, projects, evaluation, rankings

# ── App Setup ─────────────────────────────────────────────────────────────────

app = FastAPI(
    title="SkillMatchX API",
    description=(
        "Explainable & Fair AI-Based Internship Matching Platform.\n\n"
        "**AI Stack:**\n"
        "- Google Gemini 1.5 Flash – project analysis & candidate reasoning\n"
        "- TF-IDF + Cosine Similarity – skill-role matching\n"
        "- Weighted formula: Skills(40%) + Projects(30%) + Evaluation(20%) + CulturalFit(10%)"
    ),
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# ── CORS (allow front-end on any port) ───────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten to specific origin in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Create DB tables on startup ───────────────────────────────────────────────

@app.on_event("startup")
def startup():
    create_tables()
    print("✅ SkillMatchX DB tables created / verified.")


# ── Include Routers ───────────────────────────────────────────────────────────

app.include_router(auth.router)
app.include_router(candidates.router)
app.include_router(projects.router)
app.include_router(evaluation.router)
app.include_router(rankings.router)


# ── Root ──────────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {
        "app": "SkillMatchX API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/api/docs",
        "endpoints": {
            "auth":       ["/api/auth/signup", "/api/auth/login", "/api/auth/me"],
            "candidates": ["/api/candidates/bio", "/api/candidates/{user_id}/profile"],
            "projects":   ["/api/projects/submit", "/api/projects/{user_id}"],
            "evaluation": ["/api/evaluation/submit", "/api/evaluation/{user_id}"],
            "rankings":   ["/api/rankings", "/api/rankings/compute", "/api/rankings/{user_id}"]
        }
    }


@app.get("/api/health")
def health():
    return {"status": "ok", "message": "SkillMatchX backend is running."}
