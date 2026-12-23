# AI Resume Analyzer

## Purpose
A FastAPI service that compares a resume with a job description and returns
a structured skill match, score and explanation.

## Architecture
Resume upload -> text extraction -> LLM analysis -> JSON response.

## Setup
1. Install dependencies: py -m pip install -r requirements.txt
2. Copy .env.example to .env.
3. Add your Groq API key and model name to .env.
4. Start the server: py -m uvicorn app.main:app --reload
5. Open http://127.0.0.1:8000/docs

## API
POST /analyze accepts a PDF or TXT resume and a job_description form field.
GET /health checks the service.
POST /analyze-batch accepts up to three resumes.

## Example response
{
  "candidate_name": "Example Candidate",
  "score": 78,
  "matched_skills": ["Python"],
  "missing_skills": ["Docker"],
  "reasoning": "Python was found in the resume."
}

## Tests
Run: py -m pytest -v

## Evaluation
The included eight-record dataset is used for a repeatable consistency check.
Its current labels were generated during earlier extraction, so they are not
an independent ground-truth set for measuring true extraction accuracy.

## Limitations
The model may miss skills or interpret wording incorrectly.
Scores depend on the job description and extracted text.
Scanned PDFs may need OCR, which is not included.

## Fairness
This tool should support, not replace, human review.
Use job-related skills only. Do not score protected characteristics,
names, age, gender, ethnicity or other personal traits.
Review results for bias before using them in hiring decisions.

## Demo
Follow the checklist in TASK_2 second half/main.py.

## Test coverage

All 7 automated tests passed. Measured code coverage: 78%. Run `py -m pytest tests -v --cov=app` to reproduce.

