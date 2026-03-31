from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import date, datetime


class SkillScoreIn(BaseModel):
    skill_id: str
    skill_label: str
    score: int = Field(..., ge=0, le=4)


class FresherProfileIn(BaseModel):
    college: Optional[str] = None
    graduation_year: Optional[int] = None
    degree: Optional[str] = None
    specialization: Optional[str] = None
    aggregate_score: Optional[float] = None
    final_year_project: Optional[str] = None
    project_description: Optional[str] = None
    internships: Optional[str] = None
    certifications: Optional[str] = None
    training_attended: Optional[str] = None
    extracurricular: Optional[str] = None
    career_goal: Optional[str] = None


class ExperiencedProfileIn(BaseModel):
    years_experience: Optional[float] = None
    last_company: Optional[str] = None
    last_role: Optional[str] = None
    last_ctc: Optional[float] = None
    notice_period: Optional[int] = None
    reason_for_leaving: Optional[str] = None
    total_companies: Optional[int] = None
    domains_worked: Optional[str] = None
    key_achievements: Optional[str] = None
    project_handled: Optional[str] = None
    team_size_managed: Optional[int] = None
    client_exposure: Optional[str] = None
    college: Optional[str] = None
    degree: Optional[str] = None


class DeclarationIn(BaseModel):
    willing_to_relocate: bool
    preferred_location: Optional[str] = None
    reference_name: Optional[str] = None
    reference_contact: Optional[str] = None
    declaration_agreed: bool


class EmployeeCreateRequest(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    emergency_contact: Optional[str] = None
    blood_group: Optional[str] = None
    date_of_joining: Optional[date] = None
    team: Optional[str] = None
    manager_name: Optional[str] = None
    country: Optional[str] = None
    profile_type: str
    department: Optional[str] = None
    applications: Optional[str] = None
    fresher_data: Optional[FresherProfileIn] = None
    experienced_data: Optional[ExperiencedProfileIn] = None
    technical_skills: List[SkillScoreIn] = []
    soft_skills: List[SkillScoreIn] = []
    declarations: Optional[DeclarationIn] = None


class FitnessScoreRequest(BaseModel):
    employee_id: int
    role_id: Optional[str] = None