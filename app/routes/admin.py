from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from typing import Optional
from datetime import date

from app.models.database import get_db
from app.models.models import (
    Employee, AssessmentSummary, SkillScore, SoftSkillScore,
    FitnessScore, FresherProfile, ExperiencedProfile, Declaration, Admin
)
from app.routes.auth import get_current_admin
from app.schemas.schemas import FitnessScoreRequest
from app.services.fitness_service import score_all_roles

router = APIRouter(prefix="/admin", tags=["Admin Dashboard"])


# ── Get all employees with filters ──────────────────────────
@router.get("/employees")
def list_employees(
    keyword: Optional[str]          = Query(None),
    profile_type: Optional[str]     = Query(None),
    team: Optional[str]             = Query(None),
    department: Optional[str]       = Query(None),
    country: Optional[str]          = Query(None),
    blood_group: Optional[str]      = Query(None),
    manager_name: Optional[str]     = Query(None),
    willing_to_relocate: Optional[bool] = Query(None),
    min_overall_score: Optional[float]  = Query(None),
    max_overall_score: Optional[float]  = Query(None),
    min_experience_years: Optional[float] = Query(None),
    max_experience_years: Optional[float] = Query(None),
    skill_id: Optional[str]         = Query(None),
    min_skill_score: Optional[int]  = Query(None),
    role_match: Optional[str]       = Query(None),
    min_match_percent: Optional[float] = Query(None),
    date_from: Optional[date]       = Query(None),
    date_to: Optional[date]         = Query(None),
    sort_by: Optional[str]          = Query("submitted_at"),
    sort_order: Optional[str]       = Query("desc"),
    page: int                       = Query(1, ge=1),
    page_size: int                  = Query(20, ge=1, le=100),
    db: Session                     = Depends(get_db),
    admin: Admin                    = Depends(get_current_admin)
):
    query = db.query(Employee)

    # Keyword search
    if keyword:
        kw = f"%{keyword}%"
        query = query.filter(or_(
            Employee.name.ilike(kw),
            Employee.email.ilike(kw),
            Employee.department.ilike(kw),
            Employee.applications.ilike(kw),
            Employee.team.ilike(kw)
        ))

    # Basic filters
    if profile_type:
        query = query.filter(Employee.profile_type == profile_type)
    if team:
        query = query.filter(Employee.team.ilike(f"%{team}%"))
    if department:
        query = query.filter(Employee.department.ilike(f"%{department}%"))
    if country:
        query = query.filter(Employee.country.ilike(f"%{country}%"))
    if blood_group:
        query = query.filter(Employee.blood_group == blood_group)
    if manager_name:
        query = query.filter(Employee.manager_name.ilike(f"%{manager_name}%"))

    # Date range
    if date_from:
        query = query.filter(Employee.submitted_at >= date_from)
    if date_to:
        query = query.filter(Employee.submitted_at <= date_to)

    # Overall score filter
    if min_overall_score is not None or max_overall_score is not None:
        query = query.join(
            AssessmentSummary,
            AssessmentSummary.employee_id == Employee.id,
            isouter=True
        )
        if min_overall_score is not None:
            query = query.filter(AssessmentSummary.overall_score >= min_overall_score)
        if max_overall_score is not None:
            query = query.filter(AssessmentSummary.overall_score <= max_overall_score)

    # Experience years filter
    if min_experience_years is not None or max_experience_years is not None:
        query = query.join(
            ExperiencedProfile,
            ExperiencedProfile.employee_id == Employee.id,
            isouter=True
        )
        if min_experience_years is not None:
            query = query.filter(
                ExperiencedProfile.years_experience >= min_experience_years
            )
        if max_experience_years is not None:
            query = query.filter(
                ExperiencedProfile.years_experience <= max_experience_years
            )

    # Specific skill filter
    if skill_id and min_skill_score is not None:
        skill_sub = db.query(SkillScore.employee_id).filter(
            SkillScore.skill_id == skill_id,
            SkillScore.score >= min_skill_score
        ).subquery()
        query = query.filter(Employee.id.in_(skill_sub))

    # Relocation filter
    if willing_to_relocate is not None:
        query = query.join(
            Declaration,
            Declaration.employee_id == Employee.id,
            isouter=True
        )
        query = query.filter(
            Declaration.willing_to_relocate == willing_to_relocate
        )

    # LLM role match filter
    if role_match and min_match_percent is not None:
        fitness_sub = db.query(FitnessScore.employee_id).filter(
            FitnessScore.role_id == role_match,
            FitnessScore.match_percent >= min_match_percent
        ).subquery()
        query = query.filter(Employee.id.in_(fitness_sub))

    # Sorting
    sort_col = getattr(Employee, sort_by, Employee.submitted_at)
    if sort_order == "asc":
        query = query.order_by(sort_col.asc())
    else:
        query = query.order_by(sort_col.desc())

    # Pagination
    total = query.count()
    employees = query.offset((page - 1) * page_size).limit(page_size).all()

    results = []
    for emp in employees:
        assessment = db.query(AssessmentSummary).filter_by(
            employee_id=emp.id
        ).first()
        top_fitness = db.query(FitnessScore).filter_by(
            employee_id=emp.id
        ).order_by(FitnessScore.match_percent.desc()).first()

        results.append({
            "id": emp.id,
            "name": emp.name,
            "email": emp.email,
            "phone": emp.phone,
            "team": emp.team,
            "department": emp.department,
            "profile_type": emp.profile_type,
            "country": emp.country,
            "submitted_at": emp.submitted_at,
            "overall_score_percent": assessment.overall_score if assessment else None,
            "top_role_match": top_fitness.role_title if top_fitness else None,
            "top_match_percent": top_fitness.match_percent if top_fitness else None,
        })

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
        "employees": results
    }


# ── Get full detail of one employee ─────────────────────────
@router.get("/employees/{employee_id}")
def get_employee_detail(
    employee_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    employee = db.query(Employee).filter_by(id=employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    assessment = db.query(AssessmentSummary).filter_by(
        employee_id=employee_id
    ).first()
    tech_skills = db.query(SkillScore).filter_by(employee_id=employee_id).all()
    soft_skills = db.query(SoftSkillScore).filter_by(employee_id=employee_id).all()
    fitness = db.query(FitnessScore).filter_by(
        employee_id=employee_id
    ).order_by(FitnessScore.match_percent.desc()).all()
    declaration = db.query(Declaration).filter_by(employee_id=employee_id).first()

    profile_data = {}
    if employee.profile_type == "Fresher / New Joiner":
        fresh = db.query(FresherProfile).filter_by(employee_id=employee_id).first()
        if fresh:
            profile_data = {
                k: v for k, v in fresh.__dict__.items()
                if not k.startswith("_")
            }
    else:
        exp = db.query(ExperiencedProfile).filter_by(employee_id=employee_id).first()
        if exp:
            profile_data = {
                k: v for k, v in exp.__dict__.items()
                if not k.startswith("_")
            }

    return {
        "employee": {
            k: v for k, v in employee.__dict__.items()
            if not k.startswith("_")
        },
        "profile_data": profile_data,
        "assessment": {
            k: v for k, v in assessment.__dict__.items()
            if not k.startswith("_")
        } if assessment else None,
        "technical_skills": [
            {
                "skill_id": s.skill_id,
                "skill_label": s.skill_label,
                "score": s.score
            } for s in tech_skills
        ],
        "soft_skills": [
            {
                "skill_id": s.skill_id,
                "skill_label": s.skill_label,
                "score": s.score
            } for s in soft_skills
        ],
        "fitness_scores": [
            {
                "role_id": f.role_id,
                "role_title": f.role_title,
                "match_percent": f.match_percent,
                "strengths": f.strengths,
                "gaps": f.gaps,
                "recommendation": f.recommendation,
            } for f in fitness
        ],
        "declarations": {
            k: v for k, v in declaration.__dict__.items()
            if not k.startswith("_")
        } if declaration else None,
    }


# ── Trigger LLM fitness scoring ──────────────────────────────
@router.post("/fitness-score")
def trigger_fitness_score(
    data: FitnessScoreRequest,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    results = score_all_roles(data.employee_id, db, data.role_id)
    return {"message": "Fitness scoring complete", "results": results}


# ── Dashboard stats ──────────────────────────────────────────
@router.get("/stats")
def get_stats(
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    total      = db.query(Employee).count()
    freshers   = db.query(Employee).filter_by(
        profile_type="Fresher / New Joiner"
    ).count()
    experienced = db.query(Employee).filter_by(
        profile_type="Experienced Engineer"
    ).count()
    avg_score  = db.query(
        func.avg(AssessmentSummary.overall_score)
    ).scalar()
    team_dist  = db.query(
        Employee.team, func.count(Employee.id)
    ).group_by(Employee.team).all()

    return {
        "total_employees": total,
        "freshers": freshers,
        "experienced": experienced,
        "avg_overall_score": round(avg_score, 1) if avg_score else None,
        "team_distribution": {t: c for t, c in team_dist},
    }


# ── Filter options for dropdowns ─────────────────────────────
@router.get("/filter-options")
def get_filter_options(
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    return {
        "teams": [
            r[0] for r in db.query(Employee.team).distinct().all() if r[0]
        ],
        "departments": [
            r[0] for r in db.query(Employee.department).distinct().all() if r[0]
        ],
        "countries": [
            r[0] for r in db.query(Employee.country).distinct().all() if r[0]
        ],
        "blood_groups": [
            r[0] for r in db.query(Employee.blood_group).distinct().all() if r[0]
        ],
        "profile_types": [
            "Fresher / New Joiner",
            "Experienced Engineer"
        ],
        "managers": [
            r[0] for r in db.query(Employee.manager_name).distinct().all() if r[0]
        ],
    }