# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

"""
AIJobMatcher — On-chain AI-Powered Job Matching & Screening

A GenLayer Intelligent Contract that matches job seekers with opportunities
using AI analysis of portfolios, resumes, and GitHub profiles.

KEY FEATURES:
1. Two-phase AI pipeline (skill extraction → match scoring)
2. Multi-dimensional scoring (skills 50%, experience 30%, culture 20%)
3. Uses gl.eq_principle.prompt_non_comparative for AI consensus
4. Auto-shortlisting with configurable thresholds
5. Constructive feedback for all candidates

GENLAYER FEATURES USED:
- gl.nondet.web.get() for fetching portfolio/GitHub content
- gl.nondet.exec_prompt() for AI scoring
- gl.eq_principle.strict_eq() for deterministic consensus
- gl.eq_principle.prompt_non_comparative() for AI output consensus
- TreeMap for efficient key-value storage
- @allow_storage @dataclass for custom types
"""

from genlayer import *
import json
import typing
from dataclasses import dataclass


# ─────────────────────────────────────────────────────────────────────────────
# Storage Data Types (using @allow_storage as per GenLayer docs)
# ─────────────────────────────────────────────────────────────────────────────

@allow_storage
@dataclass
class JobPosting:
    id: str
    employer: Address
    title: str
    description: str
    required_skills: str          # JSON array
    nice_to_have_skills: str      # JSON array
    min_experience_years: u256
    salary_range: str
    remote_ok: bool
    active: bool
    shortlist_threshold: u256     # 0-100
    total_applications: u256
    shortlisted_count: u256


@allow_storage
@dataclass
class Application:
    id: str
    job_id: str
    candidate: Address
    portfolio_url: str
    github_url: str
    cover_letter: str
    status: str                   # PENDING | SHORTLISTED | REJECTED | HIRED
    overall_score: u256           # 0-100
    skill_match_score: u256
    experience_score: u256
    culture_fit_score: u256
    ai_summary: str
    ai_feedback: str


@allow_storage
@dataclass
class CandidateProfile:
    owner: Address
    total_applications: u256
    shortlisted_count: u256
    hired_count: u256


# ─────────────────────────────────────────────────────────────────────────────
# Contract
# ─────────────────────────────────────────────────────────────────────────────

class AIJobMatcher(gl.Contract):
    """
    Decentralized job matching with AI-powered screening.
    
    User Flow:
    1. Employer: post_job() with requirements
    2. Candidate: apply_to_job() with portfolio URLs
    3. Anyone: screen_application() triggers AI evaluation
    4. System: Auto-shortlist if score >= threshold
    5. Employer: mark_hired() to complete
    """
    
    # Storage using TreeMap (GenLayer's efficient key-value storage)
    jobs: TreeMap[str, JobPosting]
    applications: TreeMap[str, Application]
    profiles: TreeMap[Address, CandidateProfile]
    job_applications: TreeMap[str, str]  # "{job_id}:{candidate}" -> application_id
    
    def __init__(self):
        """Initialize with empty state (TreeMap auto-initializes to {})"""
        pass

    # ══════════════════════════════════════════════════════════════════════════
    # EMPLOYER METHODS
    # ══════════════════════════════════════════════════════════════════════════
    
    @gl.public.write
    def post_job(
        self,
        job_id: str,
        title: str,
        description: str,
        required_skills: str,
        nice_to_have: str,
        min_exp_years: u256,
        salary_range: str,
        remote_ok: bool,
        shortlist_threshold: u256
    ) -> None:
        """
        Post a new job listing.
        
        Args:
            job_id: Unique identifier
            title: Job title
            description: Full job description
            required_skills: JSON array, e.g. '["Python", "React"]'
            nice_to_have: JSON array of bonus skills
            min_exp_years: Minimum years of experience
            salary_range: e.g. "$100k-$150k"
            remote_ok: Allow remote work
            shortlist_threshold: Min score (0-100) for auto-shortlisting
        """
        if job_id in self.jobs:
            raise Exception("Job ID already exists")
        if not title or not description:
            raise Exception("Title and description required")
        if shortlist_threshold > u256(100):
            raise Exception("Threshold must be 0-100")
        
        # Use get_or_insert_default as per GenLayer docs
        job = self.jobs.get_or_insert_default(job_id)
        job.id = job_id
        job.employer = gl.message.sender_address
        job.title = title
        job.description = description
        job.required_skills = required_skills
        job.nice_to_have_skills = nice_to_have
        job.min_experience_years = min_exp_years
        job.salary_range = salary_range
        job.remote_ok = remote_ok
        job.active = True
        job.shortlist_threshold = shortlist_threshold
        job.total_applications = u256(0)
        job.shortlisted_count = u256(0)
    
    @gl.public.write
    def update_job(self, job_id: str, active: bool, new_threshold: u256) -> None:
        """Update job status or threshold. Employer only."""
        if job_id not in self.jobs:
            raise Exception("Job not found")
        job = self.jobs[job_id]
        if job.employer != gl.message.sender_address:
            raise Exception("Not authorized - employer only")
        
        job.active = active
        if new_threshold <= u256(100):
            job.shortlist_threshold = new_threshold
    
    @gl.public.write
    def mark_hired(self, application_id: str) -> None:
        """Mark a shortlisted candidate as hired. Employer only."""
        if application_id not in self.applications:
            raise Exception("Application not found")
        
        app = self.applications[application_id]
        if app.job_id not in self.jobs:
            raise Exception("Job not found")
            
        job = self.jobs[app.job_id]
        if job.employer != gl.message.sender_address:
            raise Exception("Not authorized - employer only")
        if app.status != "SHORTLISTED":
            raise Exception("Can only hire shortlisted candidates")
        
        app.status = "HIRED"
        
        # Update candidate stats
        if app.candidate in self.profiles:
            profile = self.profiles[app.candidate]
            profile.hired_count = profile.hired_count + u256(1)

    # ══════════════════════════════════════════════════════════════════════════
    # CANDIDATE METHODS
    # ══════════════════════════════════════════════════════════════════════════
    
    @gl.public.write
    def apply_to_job(
        self,
        job_id: str,
        portfolio_url: str,
        github_url: str,
        cover_letter: str
    ) -> typing.Any:
        """
        Apply to a job with portfolio links.
        
        Args:
            job_id: The job to apply for
            portfolio_url: URL to portfolio website
            github_url: URL to GitHub profile  
            cover_letter: Cover letter text (max 2000 chars)
        
        Returns:
            dict with application_id and status
        """
        if job_id not in self.jobs:
            raise Exception("Job not found")
        
        job = self.jobs[job_id]
        if not job.active:
            raise Exception("Job is not active")
        
        if not portfolio_url and not github_url:
            raise Exception("At least one URL required (portfolio or GitHub)")
        
        candidate = gl.message.sender_address
        app_key = f"{job_id}:{candidate}"
        
        if app_key in self.job_applications:
            raise Exception("Already applied to this job")
        
        # Create application using get_or_insert_default
        app_id = f"APP-{job_id}-{candidate}"
        app = self.applications.get_or_insert_default(app_id)
        app.id = app_id
        app.job_id = job_id
        app.candidate = candidate
        app.portfolio_url = portfolio_url
        app.github_url = github_url
        app.cover_letter = cover_letter[:2000]  # Limit length
        app.status = "PENDING"
        app.overall_score = u256(0)
        app.skill_match_score = u256(0)
        app.experience_score = u256(0)
        app.culture_fit_score = u256(0)
        app.ai_summary = ""
        app.ai_feedback = ""
        
        self.job_applications[app_key] = app_id
        job.total_applications = job.total_applications + u256(1)
        
        # Initialize candidate profile if needed
        if candidate not in self.profiles:
            profile = self.profiles.get_or_insert_default(candidate)
            profile.owner = candidate
            profile.total_applications = u256(0)
            profile.shortlisted_count = u256(0)
            profile.hired_count = u256(0)
        
        profile = self.profiles[candidate]
        profile.total_applications = profile.total_applications + u256(1)
        
        return {"application_id": app_id, "status": "PENDING"}
    
    @gl.public.write
    def screen_application(self, application_id: str) -> typing.Any:
        """
        Trigger AI screening for an application.
        Can be called by anyone (employer or candidate).
        
        Uses GenLayer's Equivalence Principles:
        - gl.eq_principle.strict_eq for web fetching (deterministic)
        - gl.eq_principle.prompt_non_comparative for AI scoring (semantic)
        """
        if application_id not in self.applications:
            raise Exception("Application not found")
        
        app = self.applications[application_id]
        if app.status != "PENDING":
            raise Exception("Application already screened")
        
        if app.job_id not in self.jobs:
            raise Exception("Job not found")
        job = self.jobs[app.job_id]
        
        # ═══════════════════════════════════════════════════════════════════
        # PHASE 1: Fetch content using gl.eq_principle.strict_eq
        # (deterministic - validators must get exact same content)
        # ═══════════════════════════════════════════════════════════════════
        
        portfolio_url = app.portfolio_url
        github_url = app.github_url
        
        def fetch_content() -> str:
            """Fetch portfolio and GitHub content"""
            content_parts = []
            
            if portfolio_url:
                try:
                    response = gl.nondet.web.get(portfolio_url)
                    text = response.body.decode("utf-8")[:1500]
                    content_parts.append(f"PORTFOLIO:\n{text}")
                except Exception:
                    content_parts.append("PORTFOLIO: (unavailable)")
            
            if github_url:
                try:
                    response = gl.nondet.web.get(github_url)
                    text = response.body.decode("utf-8")[:1500]
                    content_parts.append(f"GITHUB:\n{text}")
                except Exception:
                    content_parts.append("GITHUB: (unavailable)")
            
            return "\n\n".join(content_parts)
        
        # Use strict_eq for deterministic content fetching
        fetched_content = gl.eq_principle.strict_eq(fetch_content)
        
        # ═══════════════════════════════════════════════════════════════════
        # PHASE 2: AI Scoring using gl.eq_principle.prompt_non_comparative
        # (semantic consensus - validators judge if output meets criteria)
        # ═══════════════════════════════════════════════════════════════════
        
        job_title = job.title
        job_description = job.description
        job_skills = job.required_skills
        job_nice_to_have = job.nice_to_have_skills
        job_min_exp = int(job.min_experience_years)
        cover_letter = app.cover_letter
        threshold = int(job.shortlist_threshold)
        
        # Build the input for AI analysis
        def get_analysis_input() -> str:
            return f"""
JOB REQUIREMENTS:
- Title: {job_title}
- Description: {job_description[:500]}
- Required Skills: {job_skills}
- Nice-to-have: {job_nice_to_have}
- Min Experience: {job_min_exp} years

CANDIDATE PROFILE:
{fetched_content}

COVER LETTER:
{cover_letter[:500]}
"""
        
        # Use prompt_non_comparative for AI scoring
        # Leader generates scores, validators verify they meet criteria
        task = """Evaluate this job candidate and provide scores.
Return a JSON object with these exact fields:
- skill_match: 0-100 (how well skills match requirements)
- experience: 0-100 (does experience meet requirements)
- culture_fit: 0-100 (communication quality from cover letter)
- overall: 0-100 (weighted: skills*0.5 + exp*0.3 + culture*0.2)
- summary: one sentence assessment
- feedback: one actionable improvement suggestion"""
        
        criteria = """
The response must be valid JSON with numeric scores 0-100.
skill_match reflects technical skill alignment.
experience reflects years and relevance of experience.
culture_fit reflects communication quality.
overall is the weighted average.
summary is a brief professional assessment.
feedback provides constructive advice.
"""
        
        ai_result = gl.eq_principle.prompt_non_comparative(
            get_analysis_input,
            task=task,
            criteria=criteria,
        )
        
        # Parse the AI result
        try:
            # Clean potential markdown formatting
            cleaned = ai_result.replace("```json", "").replace("```", "").strip()
            scores = json.loads(cleaned)
        except Exception:
            # Fallback if JSON parsing fails
            scores = {
                "skill_match": 50,
                "experience": 50,
                "culture_fit": 50,
                "overall": 50,
                "summary": "Unable to parse AI response",
                "feedback": "Please try again"
            }
        
        # Clamp scores to 0-100
        def clamp(val):
            try:
                return max(0, min(100, int(val)))
            except:
                return 50
        
        skill_score = clamp(scores.get("skill_match", 50))
        exp_score = clamp(scores.get("experience", 50))
        culture_score = clamp(scores.get("culture_fit", 50))
        overall_score = clamp(scores.get("overall", 50))
        summary = str(scores.get("summary", ""))[:300]
        feedback = str(scores.get("feedback", ""))[:300]
        
        # ═══════════════════════════════════════════════════════════════════
        # Update state (after consensus reached)
        # ═══════════════════════════════════════════════════════════════════
        
        app.overall_score = u256(overall_score)
        app.skill_match_score = u256(skill_score)
        app.experience_score = u256(exp_score)
        app.culture_fit_score = u256(culture_score)
        app.ai_summary = summary
        app.ai_feedback = feedback
        
        # Auto-shortlist if above threshold
        if overall_score >= threshold:
            app.status = "SHORTLISTED"
            job.shortlisted_count = job.shortlisted_count + u256(1)
            if app.candidate in self.profiles:
                profile = self.profiles[app.candidate]
                profile.shortlisted_count = profile.shortlisted_count + u256(1)
        else:
            app.status = "REJECTED"
        
        return {
            "application_id": application_id,
            "status": app.status,
            "overall_score": overall_score,
            "scores": {
                "skill_match": skill_score,
                "experience": exp_score,
                "culture_fit": culture_score,
            },
            "summary": summary,
            "feedback": feedback,
        }

    # ══════════════════════════════════════════════════════════════════════════
    # VIEW METHODS (read-only, no gas, no consensus needed)
    # ══════════════════════════════════════════════════════════════════════════
    
    @gl.public.view
    def get_job(self, job_id: str) -> typing.Any:
        """Get full job details."""
        if job_id not in self.jobs:
            raise Exception("Job not found")
        j = self.jobs[job_id]
        return {
            "id": j.id,
            "employer": str(j.employer),
            "title": j.title,
            "description": j.description,
            "required_skills": j.required_skills,
            "nice_to_have_skills": j.nice_to_have_skills,
            "min_experience_years": int(j.min_experience_years),
            "salary_range": j.salary_range,
            "remote_ok": j.remote_ok,
            "active": j.active,
            "shortlist_threshold": int(j.shortlist_threshold),
            "total_applications": int(j.total_applications),
            "shortlisted_count": int(j.shortlisted_count),
        }
    
    @gl.public.view
    def get_application(self, application_id: str) -> typing.Any:
        """Get application details including scores and feedback."""
        if application_id not in self.applications:
            raise Exception("Application not found")
        a = self.applications[application_id]
        return {
            "id": a.id,
            "job_id": a.job_id,
            "candidate": str(a.candidate),
            "portfolio_url": a.portfolio_url,
            "github_url": a.github_url,
            "status": a.status,
            "scores": {
                "overall": int(a.overall_score),
                "skill_match": int(a.skill_match_score),
                "experience": int(a.experience_score),
                "culture_fit": int(a.culture_fit_score),
            },
            "ai_summary": a.ai_summary,
            "ai_feedback": a.ai_feedback,
        }
    
    @gl.public.view
    def get_candidate_profile(self, candidate_addr: str) -> typing.Any:
        """Get candidate statistics."""
        addr = Address(candidate_addr)
        if addr not in self.profiles:
            return {
                "address": candidate_addr,
                "total_applications": 0,
                "shortlisted_count": 0,
                "hired_count": 0,
                "success_rate": 0,
            }
        p = self.profiles[addr]
        total = int(p.total_applications)
        shortlisted = int(p.shortlisted_count)
        return {
            "address": candidate_addr,
            "total_applications": total,
            "shortlisted_count": shortlisted,
            "hired_count": int(p.hired_count),
            "success_rate": (shortlisted * 100 // total) if total > 0 else 0,
        }
    
    @gl.public.view
    def get_job_shortlist(self, job_id: str) -> typing.Any:
        """Get all shortlisted candidates for a job, sorted by score."""
        if job_id not in self.jobs:
            raise Exception("Job not found")
        
        shortlisted = []
        for app_id in self.applications:
            app = self.applications[app_id]
            if app.job_id == job_id and app.status == "SHORTLISTED":
                shortlisted.append({
                    "application_id": app_id,
                    "candidate": str(app.candidate),
                    "overall_score": int(app.overall_score),
                    "summary": app.ai_summary[:100],
                })
        
        # Sort by score descending
        shortlisted.sort(key=lambda x: x["overall_score"], reverse=True)
        return shortlisted
    
    @gl.public.view
    def get_my_applications(self, candidate_addr: str) -> typing.Any:
        """Get all applications for a candidate."""
        apps = []
        for app_id in self.applications:
            app = self.applications[app_id]
            if str(app.candidate) == candidate_addr:
                apps.append({
                    "application_id": app_id,
                    "job_id": app.job_id,
                    "status": app.status,
                    "overall_score": int(app.overall_score),
                    "feedback": app.ai_feedback[:100] if app.ai_feedback else "",
                })
        return apps
