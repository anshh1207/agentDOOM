import enum
from datetime import datetime, date
from sqlalchemy import (
    Column, Integer, String, Text, Float, Boolean, DateTime, Date,
    ForeignKey, Enum, JSON, UniqueConstraint
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

# --- ENUMS (Aligned to SRS Business Rules) ---

class UserRole(str, enum.Enum):
    EMPLOYEE = "Employee"
    ADMINISTRATION = "Administration"
    ADMIN = "Admin"

class AccountStatus(str, enum.Enum):
    ACTIVE = "Active"
    INACTIVE = "Inactive"
    SUSPENDED = "Suspended"

class BadgeType(str, enum.Enum):
    NONE = "None"
    YELLOW_TICK = "Yellow_Tick"  # Genuine new companies & startups
    BLUE_TICK = "Blue_Tick"      # Highly verified established companies

class VerificationStatus(str, enum.Enum):
    PENDING = "Pending"
    APPROVED = "Approved"
    REJECTED = "Rejected"

class JobType(str, enum.Enum):
    FULL_TIME = "Full-Time"
    PART_TIME = "Part-Time"
    INTERNSHIP = "Internship"

class JobStatus(str, enum.Enum):
    OPEN = "Open"
    CLOSED = "Closed"

class ApplicationStatus(str, enum.Enum):
    APPLIED = "Applied"
    UNDER_REVIEW = "Under Review"
    SHORTLISTED = "Shortlisted"
    INTERVIEW_SCHEDULED = "Interview Scheduled"
    SELECTED = "Selected"
    REJECTED = "Rejected"

class ConnectionType(str, enum.Enum):
    CONNECT = "Connect"
    FOLLOW = "Follow"

class ConnectionStatus(str, enum.Enum):
    PENDING = "Pending"
    ACCEPTED = "Accepted"
    REJECTED = "Rejected"

class PostType(str, enum.Enum):
    COMPANY_UPDATE = "Company_Update"
    EMPLOYEE_POST = "Employee_Post"


# --- CORE ENTITIES ---

class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), nullable=False)
    account_status = Column(Enum(AccountStatus), default=AccountStatus.ACTIVE, nullable=False)
    activity_streak = Column(Integer, default=0, nullable=False)
    last_active_date = Column(Date, default=date.today)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    employee_profile = relationship("EmployeeProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    company_profile = relationship("CompanyProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    posts = relationship("Post", back_populates="author", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class EmployeeProfile(Base):
    __tablename__ = "employee_profiles"

    employee_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), unique=True, nullable=False)
    headline = Column(String(200))
    location = Column(String(120))
    education = Column(JSON, default=list)         # List of degrees/institutions
    skills = Column(JSON, default=list)            # Technical & non-technical skills
    experience = Column(JSON, default=list)        # Work history objects
    resume_url = Column(String(500))
    extracted_resume_data = Column(JSON, default=dict)  # Populated by Gemini API
    profile_completion_score = Column(Integer, default=20)

    user = relationship("User", back_populates="employee_profile")
    quiz = relationship("EmployeeQuiz", back_populates="employee", uselist=False, cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="employee", cascade="all, delete-orphan")
    ai_matches = relationship("AIMatch", back_populates="employee", cascade="all, delete-orphan")


class EmployeeQuiz(Base):
    __tablename__ = "employee_quizzes"

    quiz_id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employee_profiles.employee_id", ondelete="CASCADE"), unique=True, nullable=False)
    qualifications = Column(String(255), nullable=False)
    tech_nontech_skills = Column(JSON, default=list, nullable=False)
    certifications = Column(JSON, default=list)
    work_experience_years = Column(Float, default=0.0)
    areas_of_interest = Column(JSON, default=list)
    preferred_role = Column(String(150), nullable=False)
    expected_salary = Column(Float, nullable=False)
    preferred_location = Column(String(120), nullable=False)
    completed_at = Column(DateTime, default=datetime.utcnow)

    employee = relationship("EmployeeProfile", back_populates="quiz")


class CompanyProfile(Base):
    __tablename__ = "company_profiles"

    company_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), unique=True, nullable=False)
    company_name = Column(String(200), nullable=False, index=True)
    website = Column(String(255))
    industry = Column(String(120))
    company_size = Column(String(50))  # e.g., "1-10", "11-50", "500+"
    description = Column(Text)
    is_startup = Column(Boolean, default=False)
    badge_type = Column(Enum(BadgeType), default=BadgeType.NONE, nullable=False)
    verification_status = Column(Enum(VerificationStatus), default=VerificationStatus.PENDING, nullable=False)

    user = relationship("User", back_populates="company_profile")
    quiz = relationship("CompanyQuiz", back_populates="company", uselist=False, cascade="all, delete-orphan")
    documents = relationship("CompanyDocument", back_populates="company", cascade="all, delete-orphan")
    jobs = relationship("JobPost", back_populates="company", cascade="all, delete-orphan")


class CompanyQuiz(Base):
    __tablename__ = "company_quizzes"

    company_quiz_id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("company_profiles.company_id", ondelete="CASCADE"), unique=True, nullable=False)
    registration_info = Column(String(255), nullable=False)
    available_positions = Column(JSON, default=list)
    required_skills = Column(JSON, default=list)
    vacancy_count = Column(Integer, default=1)
    salary_offered_range = Column(String(100))
    completed_at = Column(DateTime, default=datetime.utcnow)

    company = relationship("CompanyProfile", back_populates="quiz")


class CompanyDocument(Base):
    __tablename__ = "company_documents"

    document_id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("company_profiles.company_id", ondelete="CASCADE"), nullable=False)
    document_type = Column(String(100), nullable=False)  # Incorporation Cert, Tax License, etc.
    file_url = Column(String(500), nullable=False)
    expiry_date = Column(Date, nullable=True)  # SRS Fig 2: Checked for >= 18 months validity
    ai_verification_notes = Column(Text)       # Pre-screened by Gemini API
    verification_status = Column(Enum(VerificationStatus), default=VerificationStatus.PENDING)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    company = relationship("CompanyProfile", back_populates="documents")


class JobPost(Base):
    __tablename__ = "job_posts"

    job_id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("company_profiles.company_id", ondelete="CASCADE"), nullable=False)
    title = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=False)
    required_skills = Column(JSON, default=list, nullable=False)
    qualifications = Column(String(255))
    job_type = Column(Enum(JobType), default=JobType.FULL_TIME, nullable=False)
    salary_min = Column(Float)
    salary_max = Column(Float)
    location = Column(String(120), index=True)
    vacancies = Column(Integer, default=1)
    status = Column(Enum(JobStatus), default=JobStatus.OPEN, nullable=False)
    views_count = Column(Integer, default=0)  # Used for "Trending Jobs"
    created_at = Column(DateTime, default=datetime.utcnow)

    company = relationship("CompanyProfile", back_populates="jobs")
    applications = relationship("Application", back_populates="job", cascade="all, delete-orphan")


class Application(Base):
    __tablename__ = "applications"

    application_id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("job_posts.job_id", ondelete="CASCADE"), nullable=False)
    employee_id = Column(Integer, ForeignKey("employee_profiles.employee_id", ondelete="CASCADE"), nullable=False)
    resume_url = Column(String(500), nullable=False)
    status = Column(Enum(ApplicationStatus), default=ApplicationStatus.APPLIED, nullable=False)
    is_withdrawn = Column(Boolean, default=False, nullable=False)
    interview_details = Column(JSON, nullable=True)
    applied_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (UniqueConstraint("job_id", "employee_id", name="uq_job_employee_application"),)

    job = relationship("JobPost", back_populates="applications")
    employee = relationship("EmployeeProfile", back_populates="applications")


class AIMatch(Base):
    __tablename__ = "ai_matches"

    match_id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employee_profiles.employee_id", ondelete="CASCADE"), nullable=False)
    job_id = Column(Integer, ForeignKey("job_posts.job_id", ondelete="CASCADE"), nullable=False)
    match_score = Column(Float, nullable=False)         # 0.0 to 100.0
    match_explanation = Column(Text, nullable=False)    # Generated by Gemini API
    missing_skills = Column(JSON, default=list)         # Powers Skill Improvement suggestions
    computed_at = Column(DateTime, default=datetime.utcnow)

    employee = relationship("EmployeeProfile", back_populates="ai_matches")


class SavedJob(Base):
    __tablename__ = "saved_jobs"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employee_profiles.employee_id", ondelete="CASCADE"), nullable=False)
    job_id = Column(Integer, ForeignKey("job_posts.job_id", ondelete="CASCADE"), nullable=False)
    saved_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("employee_id", "job_id", name="uq_employee_saved_job"),)


class Connection(Base):
    __tablename__ = "connections"

    connection_id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    receiver_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    connection_type = Column(Enum(ConnectionType), default=ConnectionType.CONNECT, nullable=False)
    status = Column(Enum(ConnectionStatus), default=ConnectionStatus.PENDING, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("sender_id", "receiver_id", "connection_type", name="uq_user_connection"),)


class Message(Base):
    __tablename__ = "messages"

    message_id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    receiver_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    content = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    sent_at = Column(DateTime, default=datetime.utcnow)


class Post(Base):
    __tablename__ = "posts"

    post_id = Column(Integer, primary_key=True, index=True)
    author_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    post_type = Column(Enum(PostType), nullable=False)
    content = Column(Text, nullable=False)
    media_url = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    author = relationship("User", back_populates="posts")


class SavedPost(Base):
    __tablename__ = "saved_posts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    post_id = Column(Integer, ForeignKey("posts.post_id", ondelete="CASCADE"), nullable=False)
    saved_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("user_id", "post_id", name="uq_user_saved_post"),)


class DailyChallenge(Base):
    __tablename__ = "daily_challenges"

    challenge_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    skill_topic = Column(String(120), nullable=False)
    question = Column(Text, nullable=False)
    options = Column(JSON, nullable=False)
    correct_answer = Column(String(255), nullable=False)
    is_completed = Column(Boolean, default=False)
    completed_at = Column(DateTime, nullable=True)


class Notification(Base):
    __tablename__ = "notifications"

    notification_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    notification_type = Column(String(80), nullable=False)  # Job, Application, Message, Connection
    message = Column(String(255), nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="notifications")


class Report(Base):
    __tablename__ = "reports"

    report_id = Column(Integer, primary_key=True, index=True)
    reporter_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    reported_user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String(50), default="Open")  # Open, Resolved, Dismissed
    created_at = Column(DateTime, default=datetime.utcnow)