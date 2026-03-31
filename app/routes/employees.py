from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from app.models.database import get_db
from app.models.models import (
    Employee, FresherProfile, ExperiencedProfile,
    SkillScore, SoftSkillScore, AssessmentSummary, Declaration
)
from app.schemas.schemas import EmployeeCreateRequest
from app.services.fitness_service import score_all_roles
from app.services.email_service import send_submission_notifications
from config.settings import FORM_SCHEMA, JOB_ROLES

router = APIRouter(prefix="/employees", tags=["Employee Form"])


@router.get("/form-schema")
def get_form_schema():
    return FORM_SCHEMA


@router.get("/job-roles")
def get_job_roles():
    return JOB_ROLES


@router.post("/submit")
def submit_employee(
    data: EmployeeCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    existing = db.query(Employee).filter_by(email=data.email).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail="An employee with this email has already submitted the form."
        )

    employee = Employee(
        name=data.name, email=data.email, phone=data.phone,
        emergency_contact=data.emergency_contact, blood_group=data.blood_group,
        date_of_joining=data.date_of_joining, team=data.team,
        manager_name=data.manager_name, country=data.country,
        profile_type=data.profile_type, department=data.department,
        applications=data.applications,
    )
    db.add(employee)
    db.flush()

    if data.profile_type == "Fresher / New Joiner" and data.fresher_data:
        db.add(FresherProfile(employee_id=employee.id, **data.fresher_data.dict()))
    elif data.profile_type == "Experienced Engineer" and data.experienced_data:
        db.add(ExperiencedProfile(employee_id=employee.id, **data.experienced_data.dict()))

    for skill in data.technical_skills:
        db.add(SkillScore(
            employee_id=employee.id,
            skill_id=skill.skill_id,
            skill_label=skill.skill_label,
            score=skill.score
        ))

    for skill in data.soft_skills:
        db.add(SoftSkillScore(
            employee_id=employee.id,
            skill_id=skill.skill_id,
            skill_label=skill.skill_label,
            score=skill.score
        ))

    all_scores = [s.score for s in data.technical_skills + data.soft_skills]
    overall = round(sum(all_scores) / len(all_scores), 2) if all_scores else 0.0
    overall_percent = round((overall / 4.0) * 100, 1)

    db.add(AssessmentSummary(
        employee_id=employee.id,
        overall_score=overall_percent,
        score_details=str({s.skill_id: s.score for s in data.technical_skills + data.soft_skills})
    ))

    if data.declarations:
        db.add(Declaration(employee_id=employee.id, **data.declarations.dict()))

    db.commit()
    db.refresh(employee)

    background_tasks.add_task(score_all_roles, employee.id, db)
    background_tasks.add_task(
        send_submission_notifications,
        employee.email,
        employee.name,
        employee.profile_type,
        overall_percent
    )

    return {
        "message": "Form submitted successfully",
        "employee_id": employee.id,
        "overall_score_percent": overall_percent,
        "note": "Fitness scoring against job roles is running in background."
    }