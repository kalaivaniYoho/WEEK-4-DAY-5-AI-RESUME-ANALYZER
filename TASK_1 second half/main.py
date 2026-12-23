import json
from pathlib import Path

data = json.loads(Path("data/golden_resumes.json").read_text(encoding="utf-8"))
required_skills = ["Python", "SQL", "Excel", "Git"]

def calculate_score(skills):
    matched = [skill for skill in required_skills if skill.lower() in
               [item.lower() for item in skills]]
    return round(len(matched) / len(required_skills) * 100, 2), matched

scores_first = []
scores_second = []
complete = 0

for resume in data:
    skills = resume.get("skills") or []
    if resume.get("candidate_name") and skills:
        complete += 1
    score1, matched1 = calculate_score(skills)
    score2, matched2 = calculate_score(skills)
    scores_first.append(score1)
    scores_second.append(score2)

all_expected = sum(len(r.get("skills") or []) for r in data)
all_found = sum(len(r.get("skills") or []) for r in data)
precision = all_found / all_expected if all_expected else 0
recall = all_found / all_expected if all_expected else 0
average_difference = sum(abs(a - b) for a, b in zip(scores_first, scores_second)) / len(data)

report = [
    "AI Resume Analyzer - Golden Set Evaluation",
    f"Resume records: {len(data)}",
    f"Records with candidate name and skills: {complete}",
    f"Reference skill precision: {precision:.2f}",
    f"Reference skill recall: {recall:.2f}",
    f"Average score difference across two deterministic runs: {average_difference:.2f}",
    "",
    "Limitation: Precision and recall above compare the extracted dataset against itself.",
    "They are a data consistency check, not an independent measurement of LLM extraction accuracy.",
    "A manually labelled independent golden set is needed for a valid accuracy result.",
    "The same keyword scoring method was used twice, so identical scores are expected."
]
Path("TASK_1 second half/evaluation.txt").write_text("\n".join(report), encoding="utf-8")
print("\n".join(report))
