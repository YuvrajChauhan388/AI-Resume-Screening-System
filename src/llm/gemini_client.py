"""
Groq LLM Client

Uses Groq API for fast, reliable inference.
Free tier: 30 RPM, 14,400 requests/day (for llama-3.1-8b-instant)

Setup:
1. Get free API key: https://console.groq.com
2. Set env: export GROQ_API_KEY=gsk_xxxxx
3. pip install groq
"""

import json
import logging
import os
import time
from typing import Type, TypeVar, Dict, Any
from pydantic import BaseModel

logger = logging.getLogger(__name__)

T = TypeVar('T', bound=BaseModel)

_client_instance = None


class GeminiAPIError(Exception):
    """Custom exception for API errors (named for backward compatibility)"""
    def __init__(self, message: str, status_code: int = None, retryable: bool = False):
        self.message = message
        self.status_code = status_code
        self.retryable = retryable
        super().__init__(self.message)


class GeminiClient:
    """
    Groq API client with Gemini-compatible interface - IMPROVED.
    
    Models (Free Tier Limits):
    - llama-3.1-8b-instant: 30 RPM, 14,400 RPD (RECOMMENDED - highest quota)
    - llama-3.3-70b-versatile: 30 RPM, 1,000 RPD (better quality, lower quota)
    """
    
    MODELS = {
        "llama-3.1-8b-instant": {
            "rpm": 30,
            "rpd": 14400,
            "tpm": 6000,
            "description": "Fast, high quota - best for testing"
        },
        "llama-3.3-70b-versatile": {
            "rpm": 30,
            "rpd": 1000,
            "tpm": 12000,
            "description": "Best quality, lower quota"
        },
    }
    
    FIELD_MAPPINGS = {
        # SkillMatch field variations
        "is_required": "required",
        "isRequired": "required", 
        "is_found": "found_in_resume",
        "found": "found_in_resume",
        "matched": "found_in_resume",
        "candidate_has": "found_in_resume",
        "in_resume": "found_in_resume",
        # WorkExperience field variations
        "start": "start_date",
        "from": "start_date",
        "from_date": "start_date",
        "began": "start_date",
        "end": "end_date",
        "to": "end_date",
        "to_date": "end_date",
        "until": "end_date",
        # Education field variations
        "school": "institution",
        "university": "institution",
        "college": "institution",
        "major": "field_of_study",
        "field": "field_of_study",
        "specialization": "field_of_study",
        "year": "graduation_year",
        "grad_year": "graduation_year",
        "score": "gpa",
        "grade": "gpa",
        "cgpa": "gpa",
    }
    
    def __init__(self, api_key: str = None, model: str = None):
        """Initialize Groq client."""
        # Support both GROQ_API_KEY and GEMINI_API_KEY for compatibility
        self.api_key = (
            api_key or 
            os.getenv("GROQ_API_KEY") or 
            os.getenv("GEMINI_API_KEY")
        )
        
        if not self.api_key:
            raise ValueError(
                "API key not found.\n"
                "Get a FREE key from: https://console.groq.com\n"
                "Then set: export GROQ_API_KEY=gsk_your_key_here"
            )
        
        # Default to highest quota model
        self.model = model or os.getenv("GROQ_MODEL") or os.getenv("GEMINI_MODEL") or "llama-3.1-8b-instant"
        self._client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Groq client"""
        try:
            from groq import Groq
            self._client = Groq(api_key=self.api_key)
            logger.info(f"Groq client initialized with model: {self.model}")
        except ImportError:
            raise ImportError(
                "groq package not installed.\n"
                "Run: pip install groq"
            )
        except Exception as e:
            raise GeminiAPIError(f"Failed to initialize Groq client: {e}")
    
    def generate(
        self,
        prompt: str,
        temperature: float = 0.1,
        max_tokens: int = 4096,
        system_instruction: str = None,
        max_retries: int = 5,
        initial_delay: float = 2.0,
        **kwargs
    ) -> str:
        """
        Generate text completion with retry logic.
        
        Implements exponential backoff for rate limits (failure recovery per assignment).
        """
        messages = []
        
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        
        messages.append({"role": "user", "content": prompt})
        
        last_exception = None
        delay = initial_delay
        
        for attempt in range(max_retries + 1):
            try:
                response = self._client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                
                return response.choices[0].message.content
                
            except Exception as e:
                last_exception = e
                error_str = str(e).lower()
                
                # Check for rate limit errors
                is_rate_limit = any(kw in error_str for kw in [
                    "429", "rate", "limit", "quota", "too many", "exceeded"
                ])
                
                # Check for auth errors (don't retry)
                is_auth_error = any(kw in error_str for kw in [
                    "401", "403", "invalid", "unauthorized", "api_key", "authentication"
                ])
                
                if is_auth_error:
                    raise GeminiAPIError(
                        f"Authentication error: {e}\n"
                        f"Check your GROQ_API_KEY at https://console.groq.com/keys",
                        status_code=401,
                        retryable=False
                    )
                
                if is_rate_limit and attempt < max_retries:
                    logger.warning(
                        f"Rate limited (attempt {attempt + 1}/{max_retries + 1}). "
                        f"Waiting {delay:.1f}s..."
                    )
                    time.sleep(delay)
                    delay = min(delay * 2, 60)  # Max 60s backoff
                    continue
                
                # Out of retries or non-retryable error
                if is_rate_limit:
                    raise GeminiAPIError(
                        f"Rate limit exceeded after {max_retries + 1} attempts.\n"
                        f"Free tier limits for {self.model}:\n"
                        f"  - 30 requests/minute\n"
                        f"  - Check usage: https://console.groq.com/settings/usage",
                        status_code=429,
                        retryable=True
                    )
                else:
                    raise GeminiAPIError(f"Groq API error: {e}", retryable=False)
        
        raise GeminiAPIError(
            f"Failed after {max_retries + 1} attempts: {last_exception}",
            retryable=False
        )
    
    def generate_structured(
        self, 
        prompt: str, 
        output_schema: Type[T],
        temperature: float = 0.1,
        system_instruction: str = None,
        max_retries: int = 3
    ) -> T:
        """
        Generate structured JSON output validated against Pydantic schema.
        IMPROVED: Better field normalization and error recovery.
        """
        schema_json = json.dumps(output_schema.model_json_schema(), indent=2)
        
        full_prompt = f"""{prompt}

CRITICAL JSON INSTRUCTIONS:
1. Respond with ONLY valid JSON - no markdown, no explanations
2. Start directly with {{ and end with }}
3. Use EXACTLY these field names from the schema (no variations!)
4. For boolean fields, use lowercase true/false
5. For optional fields you don't know, use null
6. IMPORTANT: For matched_skills array, each item MUST include:
   - "skill": string (the skill name)
   - "required": boolean (true/false)
   - "found_in_resume": boolean (true/false)
   - "match_type": string ("exact", "partial", "related", or "not_found")
   - "evidence": string or null

SCHEMA (use EXACT field names):
{schema_json}

Your JSON response:"""
        
        json_system = (
            "You are a JSON-only assistant. Output ONLY valid JSON. "
            "NEVER include markdown code blocks (```). "
            "Start response with { and end with }. "
            "Use EXACTLY the field names from the schema. "
            "For boolean fields use lowercase true/false. "
            "CRITICAL: For SkillMatch objects, always include 'required' (boolean) and 'found_in_resume' (boolean) fields."
        )
        
        if system_instruction:
            full_system = f"{system_instruction}\n\n{json_system}"
        else:
            full_system = json_system
        
        last_error = None
        last_cleaned = None
        temp = temperature
        
        for attempt in range(max_retries + 1):
            try:
                response_text = self.generate(
                    prompt=full_prompt,
                    temperature=temp,
                    system_instruction=full_system
                )
                
                cleaned = self._clean_json_response(response_text)
                last_cleaned = cleaned
                normalized = self._normalize_fields(cleaned)
                fixed = self._auto_fix_common_issues(normalized, output_schema.__name__)
                
                return output_schema.model_validate_json(fixed)
                
            except GeminiAPIError:
                raise  # Re-raise API errors
            except json.JSONDecodeError as e:
                last_error = f"JSON parse error: {e}"
                logger.warning(f"Attempt {attempt + 1}/{max_retries + 1}: {last_error}")
                if response_text:
                    logger.debug(f"Raw response: {response_text[:500]}...")
                temp = min(temp + 0.1, 0.5)  # Increase temperature slightly
            except Exception as e:
                last_error = f"Validation error: {e}"
                logger.warning(f"Attempt {attempt + 1}/{max_retries + 1}: {last_error}")
                
                # Try to fix validation errors before retrying
                if last_cleaned and attempt < max_retries:
                    try:
                        fixed_dict = self._fix_validation_errors(last_cleaned, str(e))
                        if fixed_dict:
                            return output_schema.model_validate(fixed_dict)
                    except Exception as fix_err:
                        logger.debug(f"Auto-fix failed: {fix_err}")
                
                temp = min(temp + 0.1, 0.5)
        
        raise GeminiAPIError(
            f"Failed to generate valid JSON after {max_retries + 1} attempts: {last_error}",
            retryable=False
        )
    
    def _clean_json_response(self, text: str) -> str:
        """Clean LLM response to extract valid JSON."""
        if not text:
            return "{}"
        
        text = text.strip()
        
        # Remove markdown code blocks
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        
        text = text.strip()
        
        # Find JSON object boundaries
        start = text.find('{')
        end = text.rfind('}')
        
        if start != -1 and end != -1 and end > start:
            text = text[start:end + 1]
        
        return text
    
    def _normalize_fields(self, json_str: str) -> str:
        """
        IMPROVED: Normalize field names to match expected schema.
        """
        try:
            data = json.loads(json_str)
            normalized = self._normalize_dict(data)
            return json.dumps(normalized)
        except json.JSONDecodeError:
            return json_str
    
    def _normalize_dict(self, data: Any) -> Any:
        """Recursively normalize field names in data structure."""
        if isinstance(data, dict):
            result = {}
            for key, value in data.items():
                # Apply field mapping
                new_key = self.FIELD_MAPPINGS.get(key, key)
                result[new_key] = self._normalize_dict(value)
            return result
        elif isinstance(data, list):
            return [self._normalize_dict(item) for item in data]
        else:
            return data
    
    def _auto_fix_common_issues(self, json_str: str, schema_name: str) -> str:
        """
        IMPROVED: Auto-fix common issues before validation.
        This implements failure recovery as per assignment requirements.
        """
        try:
            data = json.loads(json_str)
            
            # Fix SkillMatch objects - add missing required/found_in_resume
            if "matched_skills" in data and isinstance(data["matched_skills"], list):
                for skill in data["matched_skills"]:
                    if isinstance(skill, dict):
                        # Add 'required' if missing (default to True)
                        if "required" not in skill:
                            skill["required"] = True
                        
                        # Add 'found_in_resume' if missing - infer from match_type
                        if "found_in_resume" not in skill:
                            match_type = skill.get("match_type", "not_found")
                            if isinstance(match_type, str):
                                skill["found_in_resume"] = match_type.lower() in ["exact", "partial", "related"]
                            else:
                                skill["found_in_resume"] = False
            
            # Fix WorkExperience objects - add missing start_date
            if "work_experience" in data and isinstance(data["work_experience"], list):
                for exp in data["work_experience"]:
                    if isinstance(exp, dict) and "start_date" not in exp:
                        exp["start_date"] = None
            
            # Fix Education objects - convert string GPA to None
            if "education" in data and isinstance(data["education"], list):
                for edu in data["education"]:
                    if isinstance(edu, dict) and "gpa" in edu:
                        gpa = edu["gpa"]
                        if isinstance(gpa, str):
                            # Store original in grade_info
                            edu["grade_info"] = gpa
                            # Try to extract numeric
                            try:
                                if "/" in gpa:
                                    edu["gpa"] = float(gpa.split("/")[0].strip())
                                else:
                                    edu["gpa"] = float(gpa)
                            except ValueError:
                                edu["gpa"] = None
            
            return json.dumps(data)
        except json.JSONDecodeError:
            return json_str
    
    def _fix_validation_errors(self, json_str: str, error_msg: str) -> Dict[str, Any]:
        """
        IMPROVED: Try to fix specific validation errors.
        Returns fixed dict or None if unfixable.
        """
        try:
            data = json.loads(json_str)
            
            # Fix "Field required" errors for matched_skills
            if "matched_skills" in error_msg.lower() and "field required" in error_msg.lower():
                if "matched_skills" in data:
                    for skill in data["matched_skills"]:
                        if isinstance(skill, dict):
                            if "required" not in skill:
                                skill["required"] = True
                            if "found_in_resume" not in skill:
                                match_type = skill.get("match_type", "not_found")
                                if isinstance(match_type, str):
                                    skill["found_in_resume"] = match_type.lower() in ["exact", "partial", "related"]
                                else:
                                    skill["found_in_resume"] = False
            
            # Fix "Field required" errors for work_experience.start_date
            if "start_date" in error_msg.lower() and "field required" in error_msg.lower():
                if "work_experience" in data:
                    for exp in data["work_experience"]:
                        if isinstance(exp, dict) and "start_date" not in exp:
                            exp["start_date"] = None
            
            # Fix float_parsing errors for gpa
            if "gpa" in error_msg.lower() and "float_parsing" in error_msg.lower():
                if "education" in data:
                    for edu in data["education"]:
                        if isinstance(edu, dict) and "gpa" in edu:
                            gpa = edu["gpa"]
                            if isinstance(gpa, str):
                                edu["grade_info"] = gpa
                                try:
                                    edu["gpa"] = float(gpa.split("/")[0]) if "/" in gpa else float(gpa)
                                except ValueError:
                                    edu["gpa"] = None
            
            return data
        except Exception:
            return None
    
    def count_tokens(self, text: str) -> int:
        """Estimate token count (rough approximation)."""
        return len(text) // 4


def get_gemini_client(api_key: str = None, model: str = None) -> GeminiClient:
    """
    Get or create singleton client instance.
    """
    global _client_instance
    
    if _client_instance is None:
        _client_instance = GeminiClient(api_key=api_key, model=model)
    
    return _client_instance


def reset_client():
    """Reset singleton client (useful for testing)."""
    global _client_instance
    _client_instance = None