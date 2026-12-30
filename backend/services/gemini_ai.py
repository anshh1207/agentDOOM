import os
import json
from typing import List, Optional
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

# Initialize the official Google GenAI client using GEMINI_API_KEY from environment
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL_ID = "gemini-2.5-flash"


# --- PYDANTIC STRUCTURED OUTPUT SCHEMAS ---

class ResumeExtractionSchema(BaseModel):
    headline: str = Field(description="Professional headline inferred from resume")
    skills: List[str] = Field(description="List of technical and non-technical skills")
    education: List[str] = Field(description="Degrees, institutions, and graduation years")
    experience: List[str] = Field(description="Job titles, companies, and durations")
    certifications: List[str] = Field(description="Certifications or licenses found")
    total_experience_years: float = Field(description="Estimated total years of work experience")

class JobMatchSchema(BaseModel):
    match_score: float = Field(description="Compatibility score from 0.0 to 100.0")
    match_explanation: str = Field(description="Concise 1-2 sentence explanation of why the candidate fits or lacks fit")
    missing_skills: List[str] = Field(description="Skills required by the job that the candidate is missing")

class DocumentVerificationSchema(BaseModel):
    extracted_company_name: str = Field(description="Legal entity name found on the document")
    registration_number: Optional[str] = Field(description="CIN, GST, Incorporation ID, or license number")
    expiry_date: Optional[str] = Field(description="Expiry date in YYYY-MM-DD format if present, else null")
    is_valid_18_months: bool = Field(description="True if document is valid for >= 18 months or non-expiring incorporation cert")
    recommended_badge: str = Field(description="Recommended badge: 'Blue_Tick' for established enterprise, 'Yellow_Tick' for genuine startup, or 'None' if suspicious")
    admin_notes: str = Field(description="Brief verification summary for the Admin reviewer")

class DailyChallengeSchema(BaseModel):
    skill_topic: str = Field(description="The specific skill being tested")
    question: str = Field(description="A practical, scenario-based technical or domain question")
    options: List[str] = Field(description="Exactly 4 multiple-choice options")
    correct_answer: str = Field(description="Exact text matching the correct option")


# --- 1. AI RESUME PARSER (SRS FR-04 & Figure 3) ---

def parse_resume_pdf(file_bytes: bytes, mime_type: str = "application/pdf") -> dict:
    """
    Extracts structured profile data from an uploaded PDF resume using Gemini multimodal input.
    """
    prompt = (
        "Analyze this candidate resume and extract structured profile details accurately. "
        "Normalize skill names cleanly (e.g., 'Python', 'React', 'SQL')."
    )
    response = client.models.generate_content(
        model=MODEL_ID,
        contents=[
            types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
            prompt,
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ResumeExtractionSchema,
            temperature=0.1,
        ),
    )
    return json.loads(response.text)


# --- 2. PERSONALIZED JOB MATCHING & SKILL GAP ENGINE (SRS FR-20 to FR-22 & Figure 3) ---

def evaluate_job_match(employee_data: dict, job_data: dict) -> dict:
    """
    Compares Employee profile + Assessment Quiz data against a Job Post.
    Returns match_score (0-100), explanation, and missing_skills for Skill Improvement.
    """
    prompt = f"""
    Evaluate how well this candidate matches the job opening for agentDOOM.
    Consider technical/non-technical skills, education, experience, preferred role, location, and salary expectations.

    Candidate Profile & Quiz:
    {json.dumps(employee_data, indent=2)}

    Job Opening Criteria:
    {json.dumps(job_data, indent=2)}
    """
    response = client.models.generate_content(
        model=MODEL_ID,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=JobMatchSchema,
            temperature=0.2,
        ),
    )
    return json.loads(response.text)


# --- 3. COMPANY DOCUMENT PRE-SCREENER FOR ADMIN BADGES (SRS FR-09 to FR-14 & Figure 2) ---

def verify_company_document(file_bytes: bytes, mime_type: str, company_quiz: dict) -> dict:
    """
    Pre-screens company registration licenses/documents for the Admin verification queue.
    Checks license validity (>= 18 months per SRS Fig 2) and recommends Blue_Tick vs Yellow_Tick.
    """
    prompt = f"""
    You are an AI verification assistant helping the agentDOOM Admin team verify a company.
    Cross-check the attached registration document against the company's submitted quiz details:
    {json.dumps(company_quiz, indent=2)}

    Rules:
    - 'Blue_Tick': Established, mature companies with verified long-standing registration.
    - 'Yellow_Tick': Genuine new companies or growing startups with valid registration.
    - Flag if license validity is less than 18 months or if the company name mismatches.
    """
    response = client.models.generate_content(
        model=MODEL_ID,
        contents=[
            types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
            prompt,
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=DocumentVerificationSchema,
            temperature=0.1,
        ),
    )
    return json.loads(response.text)


# --- 4. DAILY SKILL CHALLENGE GENERATOR (SRS FR-40) ---

def generate_daily_challenge(skills: List[str], areas_of_interest: List[str]) -> dict:
    """
    Generates a daily role-specific skill challenge question tailored to the Employee's profile.
    """
    topics = skills + areas_of_interest or ["Problem Solving", "Software Engineering"]
    prompt = (
        f"Create one engaging, intermediate-level multiple-choice skill challenge question "
        f"based on one of these topics: {', '.join(topics[:6])}. "
        f"Provide exactly 4 distinct options and ensure correct_answer matches one option verbatim."
    )
    response = client.models.generate_content(
        model=MODEL_ID,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=DailyChallengeSchema,
            temperature=0.7,
        ),
    )
    return json.loads(response.text)