"""
Output Models

Pydantic models for the final screening output that matches
the Pitcrew assignment requirements exactly.

ASSIGNMENT COMPLIANCE:
- match_score: 0.0 to 1.0 ✓
- recommendation: String ✓
- requires_human: true/false ✓
- confidence: 0.0 to 1.0 ✓
- reasoning_summary: String ✓
"""

from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import List, Optional, Literal, Any
from datetime import datetime


class SkillMatch(BaseModel):
    """
    Individual skill matching result - FIXED
    
    The LLM often returns only {skill, match_type, evidence} without
    the required/found_in_resume booleans. This fixed version handles that.
    """
    skill: str = Field(description="The skill being evaluated")
    
    # Made optional with default=True (most skills in requirements are required)
    required: bool = Field(
        default=True,
        description="Whether this is a required skill"
    )
    
    # Made optional with default=False, will be inferred from match_type
    found_in_resume: bool = Field(
        default=False,
        description="Whether skill was found in resume"
    )
    
    match_type: str = Field(
        default="not_found",
        description="exact, partial, related, or not_found"
    )
    
    evidence: Optional[str] = Field(
        default=None,
        description="Where in resume this was found"
    )
    
    # Validator to auto-infer found_in_resume from match_type when not provided
    @field_validator('found_in_resume', mode='before')
    @classmethod
    def infer_found_from_match_type(cls, v: Any, info) -> bool:
        """If found_in_resume not explicitly provided, infer from match_type"""
        if v is None:
            # Access other field values from info.data
            data = info.data if hasattr(info, 'data') else {}
            match_type = data.get('match_type', 'not_found')
            if isinstance(match_type, str):
                return match_type.lower() in ['exact', 'partial', 'related']
            return False
        return bool(v)
    
    model_config = ConfigDict(
        extra='ignore'  # Ignore extra fields LLM might add
    )


class SkillsMatchResult(BaseModel):
    """Output from Skills Matcher Agent"""
    overall_score: float = Field(
        ge=0.0, 
        le=1.0,
        description="Overall skills match score"
    )
    required_skills_match_rate: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Percentage of required skills matched"
    )
    preferred_skills_match_rate: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Percentage of preferred skills matched"
    )
    matched_skills: List[SkillMatch] = Field(
        default_factory=list,
        description="Detailed skill matching results"
    )
    missing_required_skills: List[str] = Field(
        default_factory=list,
        description="Required skills not found"
    )
    missing_preferred_skills: List[str] = Field(
        default_factory=list,
        description="Preferred skills not found"
    )
    additional_skills: List[str] = Field(
        default_factory=list,
        description="Candidate skills not in requirements"
    )
    confidence: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Confidence in matching accuracy"
    )
    
    model_config = ConfigDict(
        extra='ignore'
    )


class ExperienceEvalResult(BaseModel):
    """Output from Experience Evaluator Agent"""
    overall_score: float = Field(
        ge=0.0,
        le=1.0,
        description="Overall experience relevance score"
    )
    years_experience_score: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Score based on years of experience"
    )
    relevance_score: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Score based on experience relevance"
    )
    progression_score: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Career progression score"
    )
    meets_experience_requirement: bool = Field(
        default=False,
        description="Whether minimum experience is met"
    )
    total_relevant_years: float = Field(
        default=0.0,
        description="Years of relevant experience"
    )
    relevant_roles: List[str] = Field(
        default_factory=list,
        description="Roles most relevant to the job"
    )
    experience_gaps: List[str] = Field(
        default_factory=list,
        description="Experience areas that are lacking"
    )
    strengths: List[str] = Field(
        default_factory=list,
        description="Experience strengths"
    )
    confidence: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Confidence in evaluation"
    )
    
    model_config = ConfigDict(
        extra='ignore'
    )


class ScreeningOutput(BaseModel):
    """
    Final JSON output matching Pitcrew assignment requirements EXACTLY.
    
    Required fields per assignment:
    - match_score: 0.0 to 1.0 - How well the candidate fits
    - recommendation: String - The suggested next step
    - requires_human: true/false - Should a human double-check?
    - confidence: 0.0 to 1.0 - How confident is the system?
    - reasoning_summary: String - Human-readable explanation
    """
    
    # ========== REQUIRED FIELDS (per Pitcrew assignment) ==========
    match_score: float = Field(
        ge=0.0, 
        le=1.0, 
        description="How well the candidate fits (0 = no fit, 1 = perfect fit)"
    )
    recommendation: Literal[
        "Proceed to interview", 
        "Reject", 
        "Needs manual review"
    ] = Field(description="The suggested next step")
    
    requires_human: bool = Field(
        description="Should a human double-check this decision?"
    )
    confidence: float = Field(
        ge=0.0, 
        le=1.0,
        description="How confident is the system in its decision?"
    )
    reasoning_summary: str = Field(
        description="A human-readable explanation of why this decision was made"
    )
    
    # ========== ADDITIONAL CONTEXT (enhances explainability) ==========
    strengths: List[str] = Field(
        default_factory=list,
        description="Candidate's key strengths"
    )
    concerns: List[str] = Field(
        default_factory=list,
        description="Areas of concern"
    )
    skill_gaps: List[str] = Field(
        default_factory=list,
        description="Missing skills"
    )
    
    # Detailed scores (for transparency)
    skills_score: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Score from skills matching"
    )
    experience_score: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Score from experience evaluation"
    )
    
    # Metadata
    candidate_name: Optional[str] = Field(
        default=None,
        description="Candidate name for reference"
    )
    job_title: Optional[str] = Field(
        default=None,
        description="Job title evaluated against"
    )
    evaluation_timestamp: str = Field(
        default_factory=lambda: datetime.now().isoformat(),
        description="When this evaluation was performed"
    )
    
    # Human review reasons (for human-in-the-loop design per assignment)
    human_review_reasons: List[str] = Field(
        default_factory=list,
        description="Why human review is recommended"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "match_score": 0.76,
                "recommendation": "Proceed to interview",
                "requires_human": True,
                "confidence": 0.81,
                "reasoning_summary": "Strong backend skills with Python and Django. Limited exposure to large-scale system design. Recommend interview to assess scaling knowledge.",
                "strengths": [
                    "7 years Python experience",
                    "Strong API development background"
                ],
                "concerns": [
                    "No Kubernetes experience"
                ],
                "skill_gaps": ["Kubernetes", "Large-scale system design"]
            }
        },
        extra='ignore'
    )


def create_error_output(error_message: str, candidate_name: str = None) -> ScreeningOutput:
    """
    Create an error output when processing fails.
    
    This ensures the system gracefully handles failures and flags
    them for human review (human-in-the-loop design per assignment).
    """
    return ScreeningOutput(
        match_score=0.0,
        recommendation="Needs manual review",
        requires_human=True,
        confidence=0.0,
        reasoning_summary=f"Processing error: {error_message}",
        candidate_name=candidate_name,
        human_review_reasons=[f"System error: {error_message}"]
    )