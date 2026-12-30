import sys
import os
from datetime import datetime, date, timedelta

# Ensure backend directory is in Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal, engine
from models import (
    Base, User, UserRole, AccountStatus,
    EmployeeProfile, EmployeeQuiz,
    CompanyProfile, CompanyQuiz, CompanyDocument, BadgeType, VerificationStatus,
    JobPost, JobType, JobStatus,
    Application, ApplicationStatus,
    AIMatch, Connection, ConnectionType, ConnectionStatus,
    Message, Post, PostType, DailyChallenge, Notification
)

# Use your existing password hashing helper if available, else fallback
try:
    from security import get_password_hash
except ImportError:
    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    def get_password_hash(password: str) -> str:
        return pwd_context.hash(password)


def seed_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Check if demo data already exists
        if db.query(User).filter(User.email == "arjun.sharma@agentdoom.demo").first():
            print("Demo dataset already exists in the database!")
            print_credentials()
            return

        hashed_pw = get_password_hash("Demo@1234")

        # ---------------------------------------------------------
        # 1. PRIVATE ADMIN ACCOUNT (Hidden from normal users - BR-01)
        # ---------------------------------------------------------
        admin_user = User(
            name="agentDOOM Root Admin",
            email="admin@agentdoom.internal",
            password_hash=hashed_pw,
            role=UserRole.ADMIN,
            account_status=AccountStatus.ACTIVE,
            activity_streak=30
        )
        db.add(admin_user)
        db.flush()

        # ---------------------------------------------------------
        # 2. COMPANIES / ADMINISTRATION ACCOUNTS (Blue & Yellow Ticks)
        # ---------------------------------------------------------
        companies_data = [
            {
                "name": "Tata Digital & Cloud Labs",
                "email": "hr@tatacloudlabs.demo",
                "website": "https://tatacloudlabs.example.com",
                "industry": "Enterprise Software & Cloud",
                "size": "500+",
                "desc": "Leading enterprise cloud infrastructure, AI platforms, and digital transformation company.",
                "is_startup": False,
                "badge": BadgeType.BLUE_TICK,
                "status": VerificationStatus.APPROVED,
                "reg_info": "CIN-U72900MH2015PLC264112",
                "positions": ["Backend Engineer", "Cloud Architect", "Data Analyst"],
                "skills": ["Python", "Java", "AWS", "PostgreSQL", "Docker"],
                "vacancies": 15,
                "salary_range": "12 LPA - 24 LPA"
            },
            {
                "name": "FinEdge Global Systems",
                "email": "careers@finedge.demo",
                "website": "https://finedge.example.com",
                "industry": "FinTech & Banking",
                "size": "500+",
                "desc": "High-frequency payment gateways and core banking software solutions.",
                "is_startup": False,
                "badge": BadgeType.BLUE_TICK,
                "status": VerificationStatus.APPROVED,
                "reg_info": "CIN-U65999MH2012PLC231089",
                "positions": ["Java Developer", "Security Engineer"],
                "skills": ["Java", "Spring Boot", "Microservices", "SQL"],
                "vacancies": 8,
                "salary_range": "14 LPA - 26 LPA"
            },
            {
                "name": "NexaGen AI Robotics",
                "email": "founders@nexagenai.demo",
                "website": "https://nexagenai.example.com",
                "industry": "Artificial Intelligence",
                "size": "11-50",
                "desc": "Seed-funded AI startup building autonomous vision and LLM workflow tools.",
                "is_startup": True,
                "badge": BadgeType.YELLOW_TICK,
                "status": VerificationStatus.APPROVED,
                "reg_info": "DPIIT-STARTUP-2025-88412",
                "positions": ["AI/ML Engineer", "Full-Stack React Developer"],
                "skills": ["Python", "FastAPI", "React", "Gemini API", "PyTorch"],
                "vacancies": 5,
                "salary_range": "8 LPA - 15 LPA"
            },
            {
                "name": "GreenCart Hyperlocal",
                "email": "talent@greencart.demo",
                "website": "https://greencart.example.com",
                "industry": "E-Commerce & Logistics",
                "size": "11-50",
                "desc": "Fast-growing sustainable quick-commerce startup operating across Mumbai and Bengaluru.",
                "is_startup": True,
                "badge": BadgeType.YELLOW_TICK,
                "status": VerificationStatus.APPROVED,
                "reg_info": "DPIIT-STARTUP-2026-10294",
                "positions": ["Frontend Intern", "Operations Analyst"],
                "skills": ["React", "JavaScript", "Tailwind CSS", "Node.js"],
                "vacancies": 6,
                "salary_range": "4 LPA - 9 LPA"
            },
            {
                "name": "StealthByte Solutions (Pending)",
                "email": "verify@stealthbyte.demo",
                "website": "https://stealthbyte.example.com",
                "industry": "Cybersecurity",
                "size": "1-10",
                "desc": "Newly registered cybersecurity consultancy awaiting Admin badge verification.",
                "is_startup": True,
                "badge": BadgeType.NONE,
                "status": VerificationStatus.PENDING,
                "reg_info": "UDYAM-MH-19-0049281",
                "positions": ["Junior Security Analyst"],
                "skills": ["Linux", "Networking", "Python"],
                "vacancies": 2,
                "salary_range": "5 LPA - 7 LPA"
            }
        ]

        company_objs = []
        for c in companies_data:
            u = User(
                name=c["name"],
                email=c["email"],
                password_hash=hashed_pw,
                role=UserRole.ADMINISTRATION,
                account_status=AccountStatus.ACTIVE,
                activity_streak=12
            )
            db.add(u)
            db.flush()

            cp = CompanyProfile(
                user_id=u.user_id,
                company_name=c["name"],
                website=c["website"],
                industry=c["industry"],
                company_size=c["size"],
                description=c["desc"],
                is_startup=c["is_startup"],
                badge_type=c["badge"],
                verification_status=c["status"]
            )
            db.add(cp)
            db.flush()

            cq = CompanyQuiz(
                company_id=cp.company_id,
                registration_info=c["reg_info"],
                available_positions=c["positions"],
                required_skills=c["skills"],
                vacancy_count=c["vacancies"],
                salary_offered_range=c["salary_range"]
            )
            doc = CompanyDocument(
                company_id=cp.company_id,
                document_type="Certificate of Incorporation & Tax License",
                file_url=f"/uploads/docs/{cp.company_id}_incorporation.pdf",
                expiry_date=date.today() + timedelta(days=730),
                ai_verification_notes=f"Verified entity '{c['name']}' ({c['reg_info']}). License valid > 18 months.",
                verification_status=c["status"]
            )
            db.add_all([cq, doc])
            company_objs.append((u, cp))

        # ---------------------------------------------------------
        # 3. EMPLOYEES / JOB SEEKERS (With Quizzes & Resumes)
        # ---------------------------------------------------------
        employees_data = [
            {
                "name": "Arjun Sharma",
                "email": "arjun.sharma@agentdoom.demo",
                "headline": "Full-Stack Developer | Python, React & Java",
                "location": "Mumbai, Maharashtra",
                "education": ["B.E. Computer Engineering - Mumbai University (2026)"],
                "skills": ["Python", "FastAPI", "React", "Java", "PostgreSQL", "Tailwind CSS"],
                "experience": ["Software Intern at CloudNova (6 months)"],
                "certs": ["AWS Cloud Practitioner", "Java Data Structures Specialist"],
                "interests": ["Backend Systems", "AI Integration", "Web Development"],
                "role": "Full-Stack Software Engineer",
                "salary": 1000000.0,
                "exp_years": 1.0,
                "streak": 9,
                "score": 95
            },
            {
                "name": "Priya Nair",
                "email": "priya.nair@agentdoom.demo",
                "headline": "AI/ML Engineer | LLMs, PyTorch & Python",
                "location": "Bengaluru, Karnataka",
                "education": ["B.Tech Artificial Intelligence & Data Science (2026)"],
                "skills": ["Python", "PyTorch", "Gemini API", "SQL", "Docker", "FastAPI"],
                "experience": ["ML Research Intern at VisionLabs (8 months)"],
                "certs": ["Google Cloud Generative AI Leader"],
                "interests": ["Generative AI", "Computer Vision", "MLOps"],
                "role": "AI/ML Engineer",
                "salary": 1200000.0,
                "exp_years": 1.2,
                "streak": 14,
                "score": 90
            },
            {
                "name": "Rohan Kulkarni",
                "email": "rohan.kulkarni@agentdoom.demo",
                "headline": "Backend Java & Microservices Developer",
                "location": "Pune, Maharashtra",
                "education": ["B.E. Information Technology (2025)"],
                "skills": ["Java", "Spring Boot", "MySQL", "REST APIs", "Git", "Linux"],
                "experience": ["Junior Backend Developer at FinServe (1.5 years)"],
                "certs": ["Oracle Certified Associate Java Programmer"],
                "interests": ["Distributed Systems", "FinTech"],
                "role": "Java Backend Developer",
                "salary": 1400000.0,
                "exp_years": 1.5,
                "streak": 5,
                "score": 85
            },
            {
                "name": "Sneha Verma",
                "email": "sneha.verma@agentdoom.demo",
                "headline": "Frontend UI/UX Developer | React & Tailwind",
                "location": "Mumbai, Maharashtra",
                "education": ["B.Sc. Computer Science (2026)"],
                "skills": ["React", "JavaScript", "Tailwind CSS", "Figma", "HTML", "CSS"],
                "experience": ["UI Design Freelancer"],
                "certs": ["Meta Front-End Developer Certificate"],
                "interests": ["Design Systems", "Frontend Architecture"],
                "role": "Frontend Developer",
                "salary": 650000.0,
                "exp_years": 0.5,
                "streak": 7,
                "score": 80
            }
        ]

        employee_objs = []
        for e in employees_data:
            u = User(
                name=e["name"],
                email=e["email"],
                password_hash=hashed_pw,
                role=UserRole.EMPLOYEE,
                account_status=AccountStatus.ACTIVE,
                activity_streak=e["streak"]
            )
            db.add(u)
            db.flush()

            ep = EmployeeProfile(
                user_id=u.user_id,
                headline=e["headline"],
                location=e["location"],
                education=e["education"],
                skills=e["skills"],
                experience=e["experience"],
                resume_url=f"/uploads/resumes/{u.user_id}_resume.pdf",
                extracted_resume_data={"skills": e["skills"], "certifications": e["certs"]},
                profile_completion_score=e["score"]
            )
            db.add(ep)
            db.flush()

            eq = EmployeeQuiz(
                employee_id=ep.employee_id,
                qualifications=e["education"][0],
                tech_nontech_skills=e["skills"],
                certifications=e["certs"],
                work_experience_years=e["exp_years"],
                areas_of_interest=e["interests"],
                preferred_role=e["role"],
                expected_salary=e["salary"],
                preferred_location=e["location"]
            )
            db.add(eq)
            employee_objs.append((u, ep))

        db.flush()

        # ---------------------------------------------------------
        # 4. JOB POSTINGS (Full-Time, Part-Time, Internship)
        # ---------------------------------------------------------
        jobs_data = [
            (company_objs[0][1].company_id, "Python & FastAPI Backend Engineer",
             "Build scalable microservice APIs and cloud-native workflows on Google Cloud & AWS.",
             ["Python", "FastAPI", "PostgreSQL", "Docker"], "B.E. / B.Tech in CS/IT",
             JobType.FULL_TIME, 1200000, 1800000, "Mumbai, Maharashtra", 5, 340),

            (company_objs[1][1].company_id, "Java Spring Boot Core Developer",
             "Design low-latency payment processing engines and secure banking APIs.",
             ["Java", "Spring Boot", "Microservices", "SQL"], "B.E. / B.Tech with 1+ yr experience",
             JobType.FULL_TIME, 1400000, 2200000, "Pune, Maharashtra", 4, 290),

            (company_objs[2][1].company_id, "Generative AI & Gemini Integration Engineer",
             "Develop autonomous multi-agent pipelines, RAG systems, and structured LLM tools.",
             ["Python", "Gemini API", "FastAPI", "React"], "B.Tech / M.Tech in AI/CS",
             JobType.FULL_TIME, 1000000, 1500000, "Bengaluru, Karnataka", 3, 510),

            (company_objs[2][1].company_id, "Full-Stack React & Python Developer",
             "Own end-to-end product features across our React dashboard and FastAPI backend.",
             ["React", "Python", "Tailwind CSS", "PostgreSQL"], "Any CS/IT Degree",
             JobType.FULL_TIME, 900000, 1400000, "Mumbai, Maharashtra", 2, 415),

            (company_objs[3][1].company_id, "Frontend React Development Intern",
             "6-month paid internship building responsive consumer storefront components.",
             ["React", "JavaScript", "Tailwind CSS", "Git"], "Final Year CS/IT Student",
             JobType.INTERNSHIP, 25000, 40000, "Mumbai, Maharashtra", 4, 620),

            (company_objs[0][1].company_id, "Part-Time Technical Content & Cloud Reviewer",
             "Review cloud architecture labs and author developer documentation (20 hrs/week).",
             ["AWS", "Linux", "Python", "Technical Writing"], "B.E. / B.Sc. CS",
             JobType.PART_TIME, 45000, 60000, "Remote / Mumbai", 2, 180),
        ]

        job_objs = []
        for cid, title, desc, skills, qual, jtype, smin, smax, loc, vac, views in jobs_data:
            jp = JobPost(
                company_id=cid,
                title=title,
                description=desc,
                required_skills=skills,
                qualifications=qual,
                job_type=jtype,
                salary_min=smin,
                salary_max=smax,
                location=loc,
                vacancies=vac,
                status=JobStatus.OPEN,
                views_count=views
            )
            db.add(jp)
            job_objs.append(jp)

        db.flush()

        # ---------------------------------------------------------
        # 5. AI MATCHES, APPLICATIONS (6-State), NETWORKING & POSTS
        # ---------------------------------------------------------
        # Sample AI Recommendations for Arjun (employee_objs[0])
        db.add_all([
            AIMatch(
                employee_id=employee_objs[0][1].employee_id,
                job_id=job_objs[0].job_id,
                match_score=92.5,
                match_explanation="Strong overlap in Python, FastAPI, and PostgreSQL matching your Mumbai preference.",
                missing_skills=["Docker"]
            ),
            AIMatch(
                employee_id=employee_objs[0][1].employee_id,
                job_id=job_objs[3].job_id,
                match_score=96.0,
                match_explanation="Exact stack match across React, Python, Tailwind CSS, and PostgreSQL.",
                missing_skills=[]
            ),
            AIMatch(
                employee_id=employee_objs[1][1].employee_id,
                job_id=job_objs[2].job_id,
                match_score=95.0,
                match_explanation="Direct alignment with your Gemini API, Python, and FastAPI experience.",
                missing_skills=["React"]
            )
        ])

        # Sample Applications across multiple statuses
        db.add_all([
            Application(
                job_id=job_objs[0].job_id,
                employee_id=employee_objs[0][1].employee_id,
                resume_url="/uploads/resumes/arjun_resume.pdf",
                status=ApplicationStatus.SHORTLISTED
            ),
            Application(
                job_id=job_objs[3].job_id,
                employee_id=employee_objs[0][1].employee_id,
                resume_url="/uploads/resumes/arjun_resume.pdf",
                status=ApplicationStatus.INTERVIEW_SCHEDULED,
                interview_details={"date": "2026-12-31", "time": "11:00 AM IST", "mode": "Google Meet"}
            ),
            Application(
                job_id=job_objs[2].job_id,
                employee_id=employee_objs[1][1].employee_id,
                resume_url="/uploads/resumes/priya_resume.pdf",
                status=ApplicationStatus.UNDER_REVIEW
            ),
            Application(
                job_id=job_objs[1].job_id,
                employee_id=employee_objs[2][1].employee_id,
                resume_url="/uploads/resumes/rohan_resume.pdf",
                status=ApplicationStatus.APPLIED
            )
        ])

        # Sample Asymmetric Connections (BR-05 compliant)
        db.add_all([
            # Employee -> Employee
            Connection(
                sender_id=employee_objs[0][0].user_id,
                receiver_id=employee_objs[1][0].user_id,
                connection_type=ConnectionType.CONNECT,
                status=ConnectionStatus.ACCEPTED
            ),
            # Employee -> Company
            Connection(
                sender_id=employee_objs[0][0].user_id,
                receiver_id=company_objs[0][0].user_id,
                connection_type=ConnectionType.FOLLOW,
                status=ConnectionStatus.ACCEPTED
            ),
            # Company -> Company
            Connection(
                sender_id=company_objs[0][0].user_id,
                receiver_id=company_objs[2][0].user_id,
                connection_type=ConnectionType.CONNECT,
                status=ConnectionStatus.ACCEPTED
            )
        ])

        # Sample Direct Messages
        db.add_all([
            Message(
                sender_id=company_objs[2][0].user_id,
                receiver_id=employee_objs[0][0].user_id,
                content="Hi Arjun! We reviewed your assessment quiz and shortlisted you for the Full-Stack React & Python role. Are you available for a technical round on Dec 31?",
                is_read=False
            ),
            Message(
                sender_id=employee_objs[1][0].user_id,
                receiver_id=employee_objs[0][0].user_id,
                content="Hey Arjun, saw your FastAPI + React project on agentDOOM! Let's connect.",
                is_read=True
            )
        ])

        # Sample Feed Posts (Company Updates & Employee Posts)
        db.add_all([
            Post(
                author_id=company_objs[0][0].user_id,
                post_type=PostType.COMPANY_UPDATE,
                content="We are expanding our Mumbai Cloud Engineering division! Hiring 5 Python & FastAPI Backend Engineers with competitive packages."
            ),
            Post(
                author_id=employee_objs[0][0].user_id,
                post_type=PostType.EMPLOYEE_POST,
                content="Excited to share that I completed my AWS Cloud Practitioner certification and built an AI-powered job portal using FastAPI, React, and Gemini API!"
            ),
            Post(
                author_id=company_objs[2][0].user_id,
                post_type=PostType.COMPANY_UPDATE,
                content="NexaGen AI Robotics just received our Yellow Tick verification on agentDOOM! Check out our open AI Engineer roles."
            )
        ])

        # Sample Daily Challenge & Notification
        db.add_all([
            DailyChallenge(
                user_id=employee_objs[0][0].user_id,
                skill_topic="FastAPI & REST Architecture",
                question="Which HTTP status code should a REST API return when a Company account attempts an unauthorized role action (e.g., following an Employee)?",
                options=["200 OK", "401 Unauthorized", "403 Forbidden", "404 Not Found"],
                correct_answer="403 Forbidden",
                is_completed=False
            ),
            Notification(
                user_id=employee_objs[0][0].user_id,
                notification_type="Application",
                message="Your application at NexaGen AI Robotics moved to Interview Scheduled!",
                is_read=False
            )
        ])

        db.commit()
        print("SUCCESS: Demo dataset inserted into agentDOOM database!")
        print_credentials()

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        db.close()


def print_credentials():
    print("\n" + "=" * 55)
    print("agentDOOM DEMO LOGIN CREDENTIALS (Password: Demo@1234)")
    print("=" * 55)
    print("1. Employee (Job Seeker) : arjun.sharma@agentdoom.demo")
    print("2. Employee (AI/ML)      : priya.nair@agentdoom.demo")
    print("3. Company (Blue Tick)   : hr@tatacloudlabs.demo")
    print("4. Company (Yellow Tick) : founders@nexagenai.demo")
    print("5. Company (Pending)     : verify@stealthbyte.demo")
    print("6. Private Admin Portal  : admin@agentdoom.internal")
    print("=" * 55 + "\n")


if __name__ == "__main__":
    seed_database()
