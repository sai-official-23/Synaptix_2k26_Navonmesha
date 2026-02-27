"""
SkillMatchX – AI Engine
Uses Google Gemini for:
  • Project depth / impact / complexity analysis
  • AI reasoning generation for candidate ranking
  • Skill gap identification & improvement suggestions
  • Cultural fit scoring
Uses TF-IDF + cosine similarity for:
  • Skill-role matching score
"""
import json
import os
import re
from typing import List, Dict, Tuple

import google.generativeai as genai
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from dotenv import load_dotenv

load_dotenv()

# ── Gemini Setup ──────────────────────────────────────────────────────────────

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

_model = None

def _get_model():
    global _model
    if _model is None and GEMINI_API_KEY:
        genai.configure(api_key=GEMINI_API_KEY)
        _model = genai.GenerativeModel("gemini-1.5-flash")
    return _model


def _gemini(prompt: str, fallback: dict) -> dict:
    """Call Gemini, return parsed JSON. Falls back to `fallback` if no key or error."""
    model = _get_model()
    if model is None:
        return fallback
    try:
        resp = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.4,
                max_output_tokens=1024,
            )
        )
        text = resp.text.strip()
        # Extract JSON block if wrapped in ```json ... ```
        match = re.search(r"```(?:json)?\s*([\s\S]+?)```", text)
        if match:
            text = match.group(1).strip()
        return json.loads(text)
    except Exception as e:
        print(f"[Gemini error] {e}")
        return fallback


# ── Skill Scoring (TF-IDF) ────────────────────────────────────────────────────

# Representative skills expected for internship roles
ROLE_SKILL_CORPUS = [
    "python machine learning deep learning tensorflow pytorch nlp computer vision",
    "react javascript typescript nodejs html css frontend web development",
    "sql databases postgresql mysql data engineering etl pipeline",
    "docker kubernetes aws cloud devops ci/cd terraform",
    "data science pandas numpy matplotlib statistics regression classification",
    "java spring boot microservices backend rest api",
    "android ios flutter mobile development kotlin swift",
    "cybersecurity networking security penetration testing",
]

_vectorizer = TfidfVectorizer(ngram_range=(1, 2))
_role_matrix = _vectorizer.fit_transform(ROLE_SKILL_CORPUS)


def compute_skill_score(skills: List[str], domain: str) -> Tuple[float, List[str]]:
    """
    Returns (score 0-100, list of matched keywords).
    Uses TF-IDF cosine similarity between candidate skills and role corpus.
    """
    if not skills:
        return 0.0, []

    candidate_text = " ".join(skills).lower()
    try:
        cand_vec = _vectorizer.transform([candidate_text])
        sims = cosine_similarity(cand_vec, _role_matrix)[0]
        best_sim = float(max(sims))
        score = round(min(best_sim * 130, 100), 1)   # scale up
        # Find matched keywords
        feature_names = _vectorizer.get_feature_names_out()
        cand_arr = cand_vec.toarray()[0]
        matched = [feature_names[i] for i in cand_arr.argsort()[::-1][:5] if cand_arr[i] > 0]
        return score, matched
    except Exception:
        return 50.0, skills[:3]


# ── Project Analysis ──────────────────────────────────────────────────────────

def analyze_project(title: str, description: str, technologies: List[str],
                    outcomes: str, complexity: str) -> dict:
    """
    Returns AI analysis with depth, impact, complexity scores + summary.
    """
    prompt = f"""
You are an expert technical evaluator for AI-based internship matching.
Analyze this project and return a JSON object with these exact fields:
- depth_score: float 0-100 (technical depth and architecture quality)
- impact_score: float 0-100 (real-world impact, quantified outcomes, deployment)
- complexity_score: float 0-100 (complexity, novel approaches, scale)
- ai_summary: string (2-3 sentence summary emphasizing strengths and 1 key weakness)

Project title: {title}
Technologies: {', '.join(technologies)}
Description: {description[:800]}
Outcomes: {outcomes or 'Not provided'}
Self-rated complexity: {complexity or 'Not provided'}

Return ONLY valid JSON. No extra text.
"""
    fallback = {
        "depth_score": _heuristic_depth(description, technologies),
        "impact_score": _heuristic_impact(outcomes or ""),
        "complexity_score": _heuristic_complexity(complexity),
        "ai_summary": f"{title} demonstrates technical use of {', '.join(technologies[:3])}. " +
                      ("Quantified outcomes strengthen this submission." if outcomes else
                       "Adding measurable outcomes would significantly improve this project's score.")
    }
    return _gemini(prompt, fallback)


def _heuristic_depth(desc: str, techs: List[str]) -> float:
    score = min(len(desc) / 15, 60)  # up to 60 for length
    score += len(techs) * 4           # 4 pts per tech
    return round(min(score, 100), 1)


def _heuristic_impact(outcomes: str) -> float:
    keywords = ["improved", "reduced", "increased", "%", "users", "deployed", "production", "saved"]
    hits = sum(1 for kw in keywords if kw.lower() in outcomes.lower())
    return round(min(hits * 15, 100), 1)


def _heuristic_complexity(complexity: str) -> float:
    mapping = {"beginner": 20, "intermediate": 50, "advanced": 80, "expert": 95}
    if not complexity:
        return 50.0
    for k, v in mapping.items():
        if k in complexity.lower():
            return float(v)
    return 50.0


def compute_project_score(analyses: List[dict]) -> float:
    """Weighted average across all projects."""
    if not analyses:
        return 0.0
    score = 0.0
    for a in analyses:
        proj = (a.get("depth_score", 0) * 0.40 +
                a.get("impact_score", 0) * 0.35 +
                a.get("complexity_score", 0) * 0.25)
        score += proj
    return round(score / len(analyses), 1)


# ── Evaluation Scoring ────────────────────────────────────────────────────────

def compute_evaluation_score(answers: list, time_taken: int, tab_violations: int) -> Tuple[float, dict]:
    """
    Returns (final_score 0-100, domain_breakdown dict).
    Applies time bonus and integrity penalty.
    """
    domain_counts: Dict[str, Dict] = {}
    for ans in answers:
        d = ans.get("domain", "General")
        if d not in domain_counts:
            domain_counts[d] = {"correct": 0, "total": 0}
        domain_counts[d]["total"] += 1
        if ans.get("selected_option") == ans.get("correct_option"):
            domain_counts[d]["correct"] += 1

    total = sum(v["total"] for v in domain_counts.values())
    correct = sum(v["correct"] for v in domain_counts.values())
    base_score = (correct / total * 100) if total > 0 else 0.0

    # Time bonus: finishing faster than limit gives small bonus
    time_bonus = max(0, (1800 - time_taken) / 1800 * 5) if time_taken < 1800 else 0

    # Integrity penalty: each violation -3 points
    integrity_penalty = tab_violations * 3

    final = round(max(0, min(100, base_score + time_bonus - integrity_penalty)), 1)

    domain_breakdown = {
        d: round(v["correct"] / v["total"] * 100, 1) if v["total"] > 0 else 0.0
        for d, v in domain_counts.items()
    }
    return final, domain_breakdown


# ── Cultural Fit ──────────────────────────────────────────────────────────────

def compute_cultural_fit(career_objective: str, domain: str) -> float:
    """
    NLP similarity between candidate objective and role-aligned mission text.
    """
    if not career_objective:
        return 65.0   # neutral default

    mission = (
        "We seek candidates passionate about real-world impact through technology, "
        "collaborative team environments, continuous learning, and building scalable solutions."
    )
    try:
        vect = TfidfVectorizer()
        matrix = vect.fit_transform([career_objective, mission])
        sim = float(cosine_similarity(matrix[0], matrix[1])[0][0])
        score = round(min(sim * 160 + 40, 100), 1)
        return score
    except Exception:
        return 65.0


# ── Skill Gap ─────────────────────────────────────────────────────────────────

def compute_skill_gap(candidate_skills: List[str], role_requirements: List[str]) -> Tuple[List[str], List[str]]:
    """Returns (matched_skills, missing_skills)."""
    cand_lower = {s.lower() for s in candidate_skills}
    matched, missing = [], []
    for req in role_requirements:
        if any(req.lower() in c or c in req.lower() for c in cand_lower):
            matched.append(req)
        else:
            missing.append(req)
    return matched, missing


DEFAULT_ROLE_REQUIREMENTS = [
    "Python", "Machine Learning", "SQL", "Data Structures",
    "System Design", "REST APIs", "Cloud (AWS/GCP/Azure)", "Docker", "Git"
]


def get_skill_gaps_for_candidate(skills: List[str]) -> List[str]:
    _, missing = compute_skill_gap(skills, DEFAULT_ROLE_REQUIREMENTS)
    return missing


# ── AI Reasoning + Improvement Suggestions ───────────────────────────────────

def generate_candidate_reasoning(
    name: str, domain: str, skills: List[str],
    skill_score: float, project_score: float,
    eval_score: float, cultural_fit: float,
    skill_gaps: List[str]
) -> Tuple[str, List[str]]:
    """
    Returns (ai_reasoning text, [improvement_suggestions]).
    """
    overall = round(skill_score * 0.4 + project_score * 0.3 + eval_score * 0.2 + cultural_fit * 0.1, 1)

    prompt = f"""
You are an AI evaluator for an internship matching platform. Generate a concise candidate evaluation.

Candidate: {name}
Domain: {domain}
Skills: {', '.join(skills[:8])}
Scores: Skills={skill_score}%, Projects={project_score}%, Evaluation={eval_score}%, CulturalFit={cultural_fit}%, Overall={overall}%
Skill gaps: {', '.join(skill_gaps[:4]) if skill_gaps else 'None'}

Return strict JSON:
{{
  "reasoning": "<2-3 sentences about strengths, alignment, and key gaps>",
  "suggestions": ["<actionable improvement 1>", "<actionable improvement 2>", "<actionable improvement 3>"]
}}

Be specific, professional, and data-driven. No filler phrases.
"""
    fallback = {
        "reasoning": (
            f"{name} demonstrates solid {domain} fundamentals with a {skill_score:.0f}% skill alignment. "
            f"Project evaluation score of {project_score:.0f}% indicates {'strong' if project_score > 70 else 'developing'} practical experience. "
            f"{'Skill gaps in ' + ', '.join(skill_gaps[:2]) + ' should be addressed.' if skill_gaps else 'Comprehensive skill coverage.'}"
        ),
        "suggestions": [
            f"Complete an online course in {skill_gaps[0]} to close the primary skill gap." if skill_gaps else "Contribute to an open-source project to boost profile visibility.",
            f"Add quantified metrics to project descriptions to improve impact score.",
            f"Build and deploy a domain-specific capstone project in {domain}."
        ]
    }
    result = _gemini(prompt, fallback)
    return result.get("reasoning", fallback["reasoning"]), result.get("suggestions", fallback["suggestions"])


# ── Final Score Formula ───────────────────────────────────────────────────────

def compute_final_score(skill_score: float, project_score: float,
                        eval_score: float, cultural_fit: float) -> float:
    """
    MatchScore = (SkillScore × 0.40) + (ProjectScore × 0.30)
               + (EvalScore × 0.20) + (CulturalFit × 0.10)
    """
    return round(
        skill_score  * 0.40 +
        project_score * 0.30 +
        eval_score   * 0.20 +
        cultural_fit * 0.10,
        1
    )
