import json
import httpx
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.models import (
    Employee, SkillScore, SoftSkillScore, FitnessScore,
    ExperiencedProfile, FresherProfile
)
from config.settings import settings, JOB_ROLES


def _build_employee_profile_text(employee: Employee, db: Session) -> str:
    lines = [
        f"Name: {employee.name}",
        f"Profile Type: {employee.profile_type}",
        f"Team: {employee.team}",
        f"Department: {employee.department}",
    ]

    if employee.profile_type == "Experienced Engineer":
        exp = db.query(ExperiencedProfile).filter_by(employee_id=employee.id).first()
        if exp:
            lines += [
                f"Years of Experience: {exp.years_experience}",
                f"Last Role: {exp.last_role} at {exp.last_company}",
                f"Domains Worked: {exp.domains_worked}",
                f"Key Achievements: {exp.key_achievements}",
                f"Projects: {exp.project_handled}",
            ]
    else:
        fresh = db.query(FresherProfile).filter_by(employee_id=employee.id).first()
        if fresh:
            lines += [
                f"College: {fresh.college}",
                f"Degree: {fresh.degree}",
                f"Specialization: {fresh.specialization}",
                f"Aggregate Score: {fresh.aggregate_score}%",
                f"Career Goal: {fresh.career_goal}",
            ]

    skills = db.query(SkillScore).filter_by(employee_id=employee.id).all()
    if skills:
        skill_lines = [f"  - {s.skill_label}: {s.score}/4" for s in skills]
        lines.append("Technical Skills:\n" + "\n".join(skill_lines))

    soft = db.query(SoftSkillScore).filter_by(employee_id=employee.id).all()
    if soft:
        soft_lines = [f"  - {s.skill_label}: {s.score}/4" for s in soft]
        lines.append("Soft Skills:\n" + "\n".join(soft_lines))

    return "\n".join(lines)


def _call_openai(prompt: str) -> str:
    headers = {
        "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "gpt-4o-mini",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 1024,
    }
    with httpx.Client(timeout=30) as client:
        resp = client.post(
            "https://api.openai.com/v1/chat/completions",
            json=payload,
            headers=headers
        )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def _call_anthropic(prompt: str) -> str:
    headers = {
        "x-api-key": settings.ANTHROPIC_API_KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    payload = {
        "model": "claude-3-5-haiku-20241022",
        "max_tokens": 1024,
        "messages": [{"role": "user", "content": prompt}]
    }
    with httpx.Client(timeout=30) as client:
        resp = client.post(
            "https://api.anthropic.com/v1/messages",
            json=payload,
            headers=headers
        )
    resp.raise_for_status()
    return resp.json()["content"][0]["text"]


def _call_llm(prompt: str) -> str:
    if settings.LLM_PROVIDER == "openai":
        return _call_openai(prompt)
    elif settings.LLM_PROVIDER == "anthropic":
        return _call_anthropic(prompt)
    else:
        raise HTTPException(
            status_code=500,
            detail=f"Unknown LLM provider: {settings.LLM_PROVIDER}"
        )


def score_employee_against_role(employee: Employee, role: dict, db: Session) -> dict:
    profile_text = _build_employee_profile_text(employee, db)

    prompt = f"""
You are an expert HR evaluator for an industrial automation company.
Evaluate how well this employee fits the given job role.

EMPLOYEE PROFILE:
{profile_text}

JOB ROLE:
Title: {role['title']}
Department: {role['department']}
Description: {role['description']}
Key Competencies: {', '.join(role['key_competencies'])}
Minimum Experience: {role['min_experience_years']} years
Required Skills: {', '.join(role['required_skills'])}
Preferred Skills: {', '.join(role['preferred_skills'])}

Respond ONLY in valid JSON with no extra text or markdown:
{{
  "match_percent": <number 0-100>,
  "strengths": "<3 key strengths comma separated>",
  "gaps": "<3 key gaps comma separated>",
  "recommendation": "<2 sentence hiring recommendation>"
}}
"""

    raw = _call_llm(prompt)
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    try:
        result = json.loads(raw)
        return {
            "role_id": role["id"],
            "role_title": role["title"],
            "match_percent": float(result.get("match_percent", 0)),
            "strengths": result.get("strengths", ""),
            "gaps": result.get("gaps", ""),
            "recommendation": result.get("recommendation", ""),
        }
    except (json.JSONDecodeError, KeyError) as e:
        raise HTTPException(
            status_code=500,
            detail=f"LLM response parsing failed: {str(e)}"
        )


def score_all_roles(employee_id: int, db: Session, role_id: str = None) -> list:
    employee = db.query(Employee).filter_by(id=employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    roles_to_score = JOB_ROLES["roles"]
    if role_id:
        roles_to_score = [r for r in roles_to_score if r["id"] == role_id]
        if not roles_to_score:
            raise HTTPException(
                status_code=404,
                detail=f"Role '{role_id}' not found"
            )

    results = []
    for role in roles_to_score:
        db.query(FitnessScore).filter_by(
            employee_id=employee_id,
            role_id=role["id"]
        ).delete()
        db.commit()

        scored = score_employee_against_role(employee, role, db)

        record = FitnessScore(
            employee_id=employee_id,
            role_id=scored["role_id"],
            role_title=scored["role_title"],
            match_percent=scored["match_percent"],
            strengths=scored["strengths"],
            gaps=scored["gaps"],
            recommendation=scored["recommendation"],
        )
        db.add(record)
        results.append(scored)

    db.commit()
    return results