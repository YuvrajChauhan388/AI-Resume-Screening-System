# 📖 Running Guide - Resume Screening Agent

## 🚀 Quick Setup (5 minutes)

### Step 1: Get Groq API Key (FREE - 2 minutes)

1. Go to: **https://console.groq.com**
2. Sign up (no credit card needed!)
3. Click **"API Keys"** → **"Create API Key"**
4. Copy the key (starts with `gsk_`)

### Step 2: Setup Project

```bash
# Unzip the project
unzip resume_screening_agent.zip
cd resume_screening_agent

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 3: Configure API Key

```bash
# Create .env from example
cp .env.example .env

# Edit .env and add your key
# GROQ_API_KEY=gsk_your_actual_key_here
```

**OR** set environment variable directly:
```bash
export GROQ_API_KEY=gsk_your_actual_key_here
```

### Step 4: Run!

```bash
# Test with sample data
python main.py tests/sample_data/good_fit_resume.txt tests/sample_data/sample_job_description.txt
```

---

## 📋 Usage Examples

### Basic Usage
```bash
# Screen a resume against a job description
python main.py resume.pdf job_description.txt
```

### With JSON Output
```bash
# Save results to a file
python main.py resume.pdf job.txt -o result.json
```

### Verbose Mode
```bash
# Show detailed agent execution logs
python main.py resume.pdf job.txt -v --show-logs
```

### Direct Text Job Description
```bash
# Pass job description as text (no file needed)
python main.py resume.pdf "Senior Python Developer with 5+ years experience"
```

---

## 📂 Supported File Formats

| Format | Extension | Notes |
|--------|-----------|-------|
| PDF | `.pdf` | Uses PyMuPDF for extraction |
| Word | `.docx` | Uses python-docx |
| Text | `.txt` | Plain text |

---

## 🔧 Configuration Options

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `GROQ_API_KEY` | (required) | Your Groq API key |
| `GROQ_MODEL` | `llama-3.1-8b-instant` | LLM model to use |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `CONFIDENCE_THRESHOLD` | `0.7` | Human review threshold |
| `MAX_RETRIES` | `3` | API retry attempts |

### Model Options

| Model | Daily Limit | Best For |
|-------|-------------|----------|
| `llama-3.1-8b-instant` | 14,400 | Testing, demos |
| `llama-3.3-70b-versatile` | 1,000 | Best quality |

To change model, edit `.env`:
```
GROQ_MODEL=llama-3.3-70b-versatile
```

---

## 📊 Output Format

### Successful Screening
```json
{
  "candidate_name": "John Doe",
  "job_title": "Senior Backend Engineer",
  "match_score": 0.85,
  "recommendation": "Proceed to interview",
  "requires_human": false,
  "confidence": 0.92,
  "reasoning_summary": "Strong match with relevant experience...",
  "strengths": [
    "5+ years Python experience",
    "AWS certification"
  ],
  "concerns": [
    "No Kubernetes experience"
  ],
  "skill_gaps": [
    "Container orchestration"
  ]
}
```

### Recommendations
- **"Proceed to interview"**: Match score ≥ 0.7
- **"Reject"**: Match score < 0.4
- **"Needs manual review"**: Low confidence or edge cases

---

## 🧪 Running Tests

```bash
# Run all tests
python -m pytest tests/ -v

# Run only parser tests (no API key needed)
python -m pytest tests/test_parsers.py -v
```

---

## 🔍 Troubleshooting

### "GROQ_API_KEY not configured"

```bash
# Check if .env exists
cat .env

# Make sure the key is set correctly
export GROQ_API_KEY=gsk_your_actual_key_here
```

### "groq package not found"

```bash
pip install groq
```

### Rate Limit Errors

With `llama-3.1-8b-instant`, you have:
- 30 requests/minute
- 14,400 requests/day

This is enough for ~2,880 complete screenings per day.

If you hit limits, wait 1-2 minutes or use the 70B model (different quota pool).

### JSON Parsing Errors

The system automatically retries with different temperatures. If persistent:
1. Check the resume file isn't corrupted
2. Ensure the job description has enough detail
3. Try verbose mode to see agent logs: `--show-logs`

---

## 📁 Project Structure

```
resume_screening_agent/
├── main.py                 # CLI entry point
├── requirements.txt        # Python dependencies
├── .env.example           # Environment template
├── src/
│   ├── agents/            # 5 LangGraph agents
│   │   ├── resume_parser.py
│   │   ├── job_analyzer.py
│   │   ├── skills_matcher.py
│   │   ├── experience_evaluator.py
│   │   └── decision_maker.py
│   ├── llm/               # Groq API client
│   │   └── gemini_client.py
│   ├── models/            # Pydantic schemas
│   ├── parsers/           # PDF/DOCX extraction
│   ├── utils/             # Validators
│   └── workflow/          # LangGraph orchestration
└── tests/
    ├── sample_data/       # Test files
    └── test_*.py          # Unit tests
```

---

## 🆚 Why Groq vs Gemini?

| Feature | Gemini Free | Groq Free |
|---------|-------------|-----------|
| Rate Limit | 15 RPM | 30 RPM |
| Daily Quota | ~500 | 14,400 |
| Speed | ~50 tok/s | 300+ tok/s |
| Credit Card | Not needed | Not needed |

Groq provides **2x rate limit** and **30x daily quota** at **6x the speed**!

---

## 💡 Tips for Best Results

1. **Resume Quality**: PDFs with selectable text work best
2. **Job Description**: Include clear requirements for better matching
3. **Testing**: Start with `llama-3.1-8b-instant` for unlimited testing
4. **Production**: Switch to `llama-3.3-70b-versatile` for final submissions
