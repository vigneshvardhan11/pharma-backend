from sqlalchemy import (
    Column, Integer, String, Float, Text, Date,
    DateTime, Boolean, ForeignKey, func
)
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class Admin(Base):
    __tablename__ = "admins"

    id            = Column(Integer, primary_key=True, index=True)
    email         = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name     = Column(String(255))
    is_active     = Column(Boolean, default=True)
    created_at    = Column(DateTime, server_default=func.now())

    otp_records = relationship("OtpStore", back_populates="admin", cascade="all, delete")


class OtpStore(Base):
    __tablename__ = "otp_store"

    id          = Column(Integer, primary_key=True, index=True)
    admin_id    = Column(Integer, ForeignKey("admins.id"), nullable=False)
    otp_code    = Column(String(10), nullable=False)
    expires_at  = Column(DateTime, nullable=False)
    is_used     = Column(Boolean, default=False)
    retry_count = Column(Integer, default=0)
    created_at  = Column(DateTime, server_default=func.now())

    admin = relationship("Admin", back_populates="otp_records")


class Employee(Base):
    __tablename__ = "employees"

    id                = Column(Integer, primary_key=True, index=True)
    name              = Column(String(255), nullable=False)
    email             = Column(String(255), unique=True, nullable=False, index=True)
    phone             = Column(String(50))
    emergency_contact = Column(String(100))
    blood_group       = Column(String(10))
    date_of_joining   = Column(Date)
    team              = Column(String(150))
    manager_name      = Column(String(255))
    country           = Column(String(100))
    profile_type      = Column(String(50))
    department        = Column(String(150))
    applications      = Column(Text)
    submitted_at      = Column(DateTime, server_default=func.now())
    created_at        = Column(DateTime, server_default=func.now())

    fresher_profile     = relationship("FresherProfile",     back_populates="employee", uselist=False, cascade="all, delete")
    experienced_profile = relationship("ExperiencedProfile", back_populates="employee", uselist=False, cascade="all, delete")
    skill_scores        = relationship("SkillScore",         back_populates="employee", cascade="all, delete")
    soft_skills         = relationship("SoftSkillScore",     back_populates="employee", cascade="all, delete")
    assessment          = relationship("AssessmentSummary",  back_populates="employee", uselist=False, cascade="all, delete")
    fitness_scores      = relationship("FitnessScore",       back_populates="employee", cascade="all, delete")
    declarations        = relationship("Declaration",        back_populates="employee", uselist=False, cascade="all, delete")


class FresherProfile(Base):
    __tablename__ = "fresher_profiles"

    id                  = Column(Integer, primary_key=True)
    employee_id         = Column(Integer, ForeignKey("employees.id"), unique=True)
    college             = Column(String(255))
    graduation_year     = Column(Integer)
    degree              = Column(String(255))
    specialization      = Column(String(255))
    aggregate_score     = Column(Float)
    final_year_project  = Column(Text)
    project_description = Column(Text)
    internships         = Column(Text)
    certifications      = Column(Text)
    training_attended   = Column(Text)
    extracurricular     = Column(Text)
    career_goal         = Column(Text)

    employee = relationship("Employee", back_populates="fresher_profile")


class ExperiencedProfile(Base):
    __tablename__ = "experienced_profiles"

    id                 = Column(Integer, primary_key=True)
    employee_id        = Column(Integer, ForeignKey("employees.id"), unique=True)
    years_experience   = Column(Float)
    last_company       = Column(String(255))
    last_role          = Column(String(255))
    last_ctc           = Column(Float)
    notice_period      = Column(Integer)
    reason_for_leaving = Column(Text)
    total_companies    = Column(Integer)
    domains_worked     = Column(Text)
    key_achievements   = Column(Text)
    project_handled    = Column(Text)
    team_size_managed  = Column(Integer)
    client_exposure    = Column(Text)
    college            = Column(String(255))
    degree             = Column(String(255))

    employee = relationship("Employee", back_populates="experienced_profile")


class SkillScore(Base):
    __tablename__ = "skill_scores"

    id          = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), index=True)
    skill_id    = Column(String(100))
    skill_label = Column(String(255))
    score       = Column(Integer)

    employee = relationship("Employee", back_populates="skill_scores")


class SoftSkillScore(Base):
    __tablename__ = "soft_skill_scores"

    id          = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), index=True)
    skill_id    = Column(String(100))
    skill_label = Column(String(255))
    score       = Column(Integer)

    employee = relationship("Employee", back_populates="soft_skills")


class AssessmentSummary(Base):
    __tablename__ = "assessment_summaries"

    id              = Column(Integer, primary_key=True)
    employee_id     = Column(Integer, ForeignKey("employees.id"), unique=True)
    overall_score   = Column(Float)
    section_summary = Column(Text)
    training_gaps   = Column(Text)
    strengths       = Column(Text)
    score_details   = Column(Text)
    created_at      = Column(DateTime, server_default=func.now())

    employee = relationship("Employee", back_populates="assessment")


class FitnessScore(Base):
    __tablename__ = "fitness_scores"

    id             = Column(Integer, primary_key=True)
    employee_id    = Column(Integer, ForeignKey("employees.id"), index=True)
    role_id        = Column(String(100))
    role_title     = Column(String(255))
    match_percent  = Column(Float)
    strengths      = Column(Text)
    gaps           = Column(Text)
    recommendation = Column(Text)
    scored_at      = Column(DateTime, server_default=func.now())

    employee = relationship("Employee", back_populates="fitness_scores")


class Declaration(Base):
    __tablename__ = "declarations"

    id                  = Column(Integer, primary_key=True)
    employee_id         = Column(Integer, ForeignKey("employees.id"), unique=True)
    willing_to_relocate = Column(Boolean)
    preferred_location  = Column(String(255))
    reference_name      = Column(String(255))
    reference_contact   = Column(String(255))
    declaration_agreed  = Column(Boolean)

    employee = relationship("Employee", back_populates="declarations")