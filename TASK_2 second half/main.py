demo = """
AI Resume Analyzer - 5-minute demo

1. Start: py -m uvicorn app.main:app --reload
2. Open: http://127.0.0.1:8000/docs
3. Upload a PDF or TXT resume.
4. Enter a job description.
5. Show candidate name, score, matched skills and missing skills.
6. Show reasoning, token usage and estimated cost.
7. Upload an unsupported file to demonstrate error handling.
8. Check GET /health.

Can it be wrong?
Yes. The model may miss skills or misunderstand wording.
Human review is required before hiring decisions.

How do you reduce bias?
Use job-related criteria, exclude protected characteristics,
test with diverse examples and keep a human in the decision process.
"""
print(demo)
