# 🤖 Agentic Resume Screening Assistant

> An intelligent multi-agent system that reads resumes, understands job requirements, and recommends whether candidates should proceed to interview — with clear reasoning and human oversight.

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![LangGraph](https://img.shields.io/badge/orchestration-LangGraph-green.svg)](https://github.com/langchain-ai/langgraph)
[![Groq](https://img.shields.io/badge/LLM-Groq%20Llama%203-orange.svg)](https://console.groq.com)

---

## 📖 Table of Contents

- [The Problem](#-the-problem)
- [My Solution](#-my-solution)
- [What Makes This "Agentic"](#-what-makes-this-agentic)
- [Architecture](#-architecture)
- [Quick Start](#-quick-start)
- [Usage](#-usage)
- [Sample Results](#-sample-results)
- [Design Decisions](#-design-decisions)
- [Error Handling](#-error-handling)
- [What I'd Do With More Time](#-what-id-do-with-more-time)

---

## 🎯 The Problem

Imagine you're a hiring manager receiving **hundreds of resumes** for a single job posting. Reading every single one takes forever. You need a smart assistant that can:

1. **Read** a resume (PDF or Word document)
2. **Understand** what the job requires
3. **Decide** if the candidate is worth interviewing
4. **Explain** its reasoning clearly
5. **Know** when to ask for human help

---

## 💡 My Solution

I built a **multi-agent system** where specialized AI agents work together like a hiring committee:

| Agent | Role | Like a... |
|-------|------|-----------|
| **Resume Parser** | Extracts structured data from messy resumes | Document specialist |
| **Job Analyzer** | Understands what the company needs | Requirements analyst |
| **Skills Matcher** | Compares candidate skills to job needs | Technical screener |
| **Experience Evaluator** | Assesses career relevance and progression | Senior recruiter |
| **Decision Maker** | Synthesizes everything into a recommendation | Hiring manager |

Each agent does **one job well**, passes structured data to the next, and the system makes decisions at multiple checkpoints — not just at the end.

---

## ✨ What Makes This "Agentic"

This isn't just a single LLM call with a big prompt. Here's what makes it truly agentic:

### 1. Multiple Specialized Agents
Each agent has a focused responsibility. The Resume Parser doesn't care about job requirements — it just extracts data perfectly. The Skills Matcher doesn't parse resumes — it just compares skills intelligently.

### 2. Structured Data Flow
Agents don't pass raw text to each other. They communicate through **typed Pydantic models**:

```python
# Not this: "The candidate knows Python and has 5 years experience..."
# But this:
ParsedResume(
    skills=["Python", "Django", "PostgreSQL"],
    total_years_experience=5.5,
    work_experience=[WorkExperience(...), ...]
)
```

### 3. Decisions at Multiple Checkpoints
The workflow doesn't blindly run to completion. It makes decisions based on intermediate results:

```
Decision Point 1: Resume parsing confidence < 30%? → Stop early, flag for human
Decision Point 2: Job analysis confidence < 30%? → Stop early, flag for human  
Decision Point 3: Final confidence < 70%? → Recommend human review
Decision Point 4: Skills vs Experience scores differ by > 30%? → Flag inconsistency
```

### 4. Evolving State
State accumulates as agents process. Flags, confidence scores, and logs build up — giving full transparency into how the decision was made.

### 5. Human-in-the-Loop Design
The system **knows what it doesn't know**. When uncertain, it says "I'm not sure, flag for human review" instead of guessing.

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         RESUME SCREENING WORKFLOW                           │
│                            (LangGraph StateGraph)                           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  INPUTS                                                                     │
│  ┌──────────┐    ┌─────────────────┐                                       │
│  │  Resume  │    │ Job Description │                                       │
│  │(PDF/DOCX)│    │     (Text)      │                                       │
│  └────┬─────┘    └────────┬────────┘                                       │
│       │                   │                                                 │
│       ▼                   │                                                 │
│  ┌─────────────────────┐  │                                                │
│  │  📄 RESUME PARSER   │  │                                                │
│  │      AGENT          │──┼────────► Confidence < 30%? → Early Exit        │
│  │  (Extract structure)│  │          (Decision Point 1)                    │
│  └──────────┬──────────┘  │                                                │
│             │             │                                                 │
│             ▼             ▼                                                 │
│  ┌─────────────────────────────────┐                                       │
│  │      📋 JOB ANALYZER AGENT      │                                       │
│  │    (Parse requirements)         │──► Confidence < 30%? → Early Exit     │
│  └──────────────┬──────────────────┘   (Decision Point 2)                  │
│                 │                                                           │
│       ┌─────────┴─────────┐                                                │
│       ▼                   ▼                                                 │
│  ┌──────────────┐   ┌──────────────────┐                                   │
│  │ 🎯 SKILLS    │   │ 📊 EXPERIENCE    │                                   │
│  │   MATCHER    │   │   EVALUATOR      │  (Run in sequence)                │
│  │   AGENT      │   │     AGENT        │                                   │
│  └──────┬───────┘   └────────┬─────────┘                                   │
│         │                    │                                              │
│         └────────┬───────────┘                                              │
│                  ▼                                                          │
│  ┌─────────────────────────────────┐                                       │
│  │    🧠 DECISION MAKER AGENT      │                                       │
│  │   (Final recommendation)        │──► Confidence < 70%? → Human Review   │
│  └──────────────┬──────────────────┘   Score variance > 30%? → Human Review│
│                 │                      (Decision Points 3 & 4)             │
│                 ▼                                                           │
│  ┌─────────────────────────────────┐                                       │
│  │         📤 OUTPUT               │                                       │
│  │                                 │                                       │
│  │   {                             │                                       │
│  │     "match_score": 0.76,        │                                       │
│  │     "recommendation": "...",    │                                       │
│  │     "requires_human": true,     │                                       │
│  │     "confidence": 0.81,         │                                       │
│  │     "reasoning_summary": "..."  │                                       │
│  │   }                             │                                       │
│  └─────────────────────────────────┘                                       │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.9 or higher
- A Groq API key (FREE — no credit card required)

### Step 1: Get Your API Key
1. Go to [console.groq.com](https://console.groq.com)
2. Sign up (free)
3. Create an API key

### Step 2: Setup

```bash
# Clone and enter the project
cd resume_screening_multiagent

# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Setup environment
cp .env.example .env
# Edit .env and add: GROQ_API_KEY=gsk_your_key_here
```

### Step 3: Run

```bash
python main.py path/to/resume.pdf path/to/job_description.txt
```

---

## 📖 Usage

### Basic Usage
```bash
python main.py resume.pdf job_description.txt
```

### Save Output to File
```bash
python main.py resume.pdf job_description.txt -o result.json
```

### Verbose Mode (See Agent Logs)
```bash
python main.py resume.pdf job_description.txt -v --show-logs
```

### Using Sample Data
```bash
# Good fit candidate
python main.py tests/sample_data/good_fit_resume.txt tests/sample_data/sample_job_description.txt

# Poor fit candidate  
python main.py tests/sample_data/bad_fit_resume.txt tests/sample_data/sample_job_description.txt

# Edge case (career changer)
python main.py tests/sample_data/edge_case_resume.txt tests/sample_data/sample_job_description.txt
```

---

## 📊 Sample Results

### Strong Candidate ✅
```json
{
  "match_score": 0.87,
  "recommendation": "Proceed to interview",
  "requires_human": false,
  "confidence": 0.91,
  "reasoning_summary": "Strong candidate with 6+ years of backend experience. 
    Exceeds Python requirement with Django and FastAPI expertise. Has AWS and 
    Kubernetes experience matching cloud requirements. Led teams and mentored 
    engineers, showing leadership potential. Minor gap: No direct fintech 
    experience, but strong technical foundation.",
  "strengths": [
    "6+ years Python backend development",
    "Strong system design experience (500K+ daily transactions)",
    "Cloud infrastructure expertise (AWS, Kubernetes)",
    "Leadership experience (mentored team of 5)"
  ],
  "concerns": [
    "No direct fintech/payments experience"
  ],
  "skill_gaps": []
}
```

### Poor Fit ❌
```json
{
  "match_score": 0.23,
  "recommendation": "Reject",
  "requires_human": false,
  "confidence": 0.94,
  "reasoning_summary": "Significant skills mismatch. Candidate is a frontend 
    developer with React/Vue focus, while role requires backend Python expertise. 
    No experience with databases, APIs, or cloud infrastructure mentioned in 
    requirements.",
  "strengths": [
    "Strong frontend development skills"
  ],
  "concerns": [
    "No backend development experience",
    "No Python experience",
    "Missing all required technical skills"
  ],
  "skill_gaps": [
    "Python", "Django/FastAPI", "PostgreSQL", "Redis", "AWS", "Docker"
  ]
}
```

### Edge Case (Needs Human Review) 🤔
```json
{
  "match_score": 0.52,
  "recommendation": "Needs manual review",
  "requires_human": true,
  "confidence": 0.65,
  "reasoning_summary": "Career changer with interesting potential. 8 years in 
    manufacturing with recent Python bootcamp. Shows strong analytical thinking 
    and project management. Technical skills are entry-level but learning 
    trajectory is promising. Recommend human review to assess culture fit 
    and growth potential.",
  "strengths": [
    "Strong analytical and problem-solving background",
    "Project management experience",
    "Recent intensive Python training",
    "Demonstrated ability to learn quickly"
  ],
  "concerns": [
    "Limited professional coding experience",
    "No production backend systems experience",
    "Career transition risk"
  ],
  "skill_gaps": [
    "Production Python experience",
    "Database design",
    "Cloud deployment"
  ],
  "human_review_reasons": [
    "Confidence below threshold (0.65 < 0.70)",
    "Career changer - potential vs experience trade-off",
    "Score in borderline range (0.52)"
  ]
}
```

---

## 🧠 Design Decisions

### Why 5 Separate Agents?

| Approach | Pros | Cons | My Choice |
|----------|------|------|-----------|
| Single LLM call | Fast, simple | No transparency, hard to debug | ❌ |
| 5 specialized agents | Debuggable, modular, clear reasoning | More API calls | ✅ |

I chose modularity because:
- Each agent's output can be inspected independently
- Errors are traceable to specific agents
- Individual agents can be improved without affecting others
- Matches how real hiring committees work

### Why LangGraph?

LangGraph provides:
- **StateGraph**: Clean state management across agents
- **Checkpointing**: Can resume from failures
- **Conditional edges**: Enables decision points and branching
- **Built-in persistence**: State survives across runs

### Why Groq?

- **Free tier**: 14,400 requests/day — enough for serious development
- **Fast inference**: Llama 3 models with <100ms latency
- **No credit card**: Zero barrier to run this project

### Confidence Thresholds

| Threshold | Value | Reasoning |
|-----------|-------|-----------|
| Early exit | < 0.30 | Data too unreliable to continue |
| Human review | < 0.70 | Not confident enough for automated decision |
| Score variance | > 0.30 | Skills and experience tell different stories |

These are intentionally **conservative** — better to flag for human review than miss a good candidate or pass a bad one.

---

## 🛡 Error Handling

The system handles failures gracefully at every level:

### API Rate Limits
```
Rate limited → Wait with exponential backoff → Retry up to 5 times
```

### Unparseable Resume
```
PDF extraction fails → Flag for human review → Continue with available data
```

### LLM Returns Invalid JSON
```
JSON parse error → Clean response → Retry with higher temperature → Up to 3 attempts
```

### Validation Errors
```
Schema mismatch → Auto-fix missing fields → Apply defaults → Retry validation
```

### Example Error Output
```json
{
  "match_score": 0.0,
  "recommendation": "Needs manual review",
  "requires_human": true,
  "confidence": 0.0,
  "reasoning_summary": "Processing error: Unable to extract text from resume PDF",
  "human_review_reasons": ["System error: PDF parsing failed"]
}
```

The system **never crashes silently** — every error is surfaced with clear messaging and flagged for human attention.

---

## 🔮 What I'd Do With More Time

### Immediate Improvements

1. **Batch Processing**
   - Process multiple resumes against one job description
   - Rank candidates against each other
   - Generate comparison reports

2. **Semantic Skill Matching**
   - Use embeddings instead of keyword matching
   - Better handling of skill variations ("ML" = "Machine Learning")
   - Industry-specific skill taxonomies

3. **Resume Format Handling**
   - Better extraction from complex PDF layouts
   - Handle scanned documents with OCR
   - Support more formats (images, LinkedIn exports)

### Medium-Term Features

4. **API Layer**
   - REST API for integration with ATS systems
   - Webhook support for async processing
   - Rate limiting and authentication

5. **Feedback Loop**
   - Track which recommendations led to good hires
   - Use feedback to improve scoring weights
   - A/B test different prompts

6. **Bias Detection**
   - Analyze decisions for demographic patterns
   - Flag potentially biased language in job descriptions
   - Ensure consistent evaluation across backgrounds

### Long-Term Vision

7. **Custom Models**
   - Fine-tune on company-specific hiring data
   - Learn company culture fit indicators
   - Adapt to different roles and seniority levels

8. **Interview Preparation**
   - Generate role-specific interview questions
   - Highlight areas to probe based on gaps
   - Create candidate briefing documents

---

## 📁 Project Structure

```
resume_screening_multiagent/
├── main.py                      # Entry point
├── requirements.txt             # Dependencies
├── .env.example                 # Environment template
│
├── src/
│   ├── agents/                  # The 5 specialized agents
│   │   ├── resume_parser.py     # Extracts structured data
│   │   ├── job_analyzer.py      # Parses requirements
│   │   ├── skills_matcher.py    # Compares skills
│   │   ├── experience_evaluator.py  # Assesses experience
│   │   └── decision_maker.py    # Final recommendation
│   │
│   ├── models/                  # Pydantic data models
│   │   ├── resume.py            # ParsedResume, WorkExperience, Education
│   │   ├── job.py               # JobRequirements, Requirement
│   │   ├── output.py            # ScreeningOutput, SkillMatch
│   │   └── state.py             # LangGraph state definition
│   │
│   ├── llm/
│   │   └── gemini_client.py     # Groq API client with retry logic
│   │
│   ├── parsers/                 # Document extraction
│   │   ├── pdf_parser.py        # PDF text extraction
│   │   └── docx_parser.py       # Word document extraction
│   │
│   └── workflow/
│       └── graph.py             # LangGraph workflow definition
│
└── tests/
    └── sample_data/             # Test resumes and job descriptions
```

---

## 🧪 Running Tests

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run specific test file
pytest tests/test_agents.py -v
```

---

## 📝 Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GROQ_API_KEY` | Yes | - | Your Groq API key |
| `GROQ_MODEL` | No | `llama-3.1-8b-instant` | Model to use |
| `LOG_LEVEL` | No | `INFO` | Logging verbosity |

---

## 🙏 Acknowledgments

- [LangGraph](https://github.com/langchain-ai/langgraph) for the orchestration framework
- [Groq](https://groq.com) for fast, free LLM inference
- [Pydantic](https://docs.pydantic.dev) for data validation

---

<div align="center">

</div>