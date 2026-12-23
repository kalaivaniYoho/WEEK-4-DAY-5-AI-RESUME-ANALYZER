cases = [
    ("Unsupported file type", 415, "Only PDF and TXT resumes are supported."),
    ("Empty resume file", 400, "Resume file is empty."),
    ("File larger than 5 MB", 413, "Resume file exceeds the 5 MB limit."),
    ("Resume text too long", 413, "Resume exceeds the allowed text length."),
    ("LLM failure or invalid response", 502, "Resume analysis failed. Please try again."),
    ("LLM not configured", 503, "LLM service is not configured.")
]

print("Failure case | Status code | Message")
for case, status, message in cases:
    print(f"{case} | {status} | {message}")
