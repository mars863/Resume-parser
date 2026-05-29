import os
import pickle
import re


import docx
import pandas as pd
from flask import Flask, jsonify, render_template, request
from werkzeug.utils import secure_filename

try:
    import PyPDF2
except ImportError:
    import pypdf as PyPDF2


# =========================================================
# FLASK APP CONFIG
# =========================================================

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5MB limit


# =========================================================
# LOAD MODEL
# =========================================================

with open("model.pkl", "rb") as file:
    artifact = pickle.load(file)

if isinstance(artifact, dict):
    model = artifact["model"]
    SKILL_VOCABULARY = artifact.get("skill_vocabulary", [])
    NUMERIC_COLUMNS = artifact.get("numeric_columns", [])
else:
    model = artifact
    SKILL_VOCABULARY = []
    NUMERIC_COLUMNS = []


# =========================================================
# DEFAULT JOB DESCRIPTION
# =========================================================

DEFAULT_JOB_DESCRIPTION = """
Python developer role requiring Python, SQL, machine learning,
communication, projects, APIs, teamwork, problem solving,
internship or practical experience.
"""


# =========================================================
# PDF TEXT EXTRACTION
# =========================================================

def extract_pdf_text(file):
    try:
        text = ""

        stream = getattr(file, "stream", file)
        reader = PyPDF2.PdfReader(stream)

        for page in reader.pages:
            extracted = page.extract_text()

            if extracted:
                text += extracted + " "

        return text.strip()

    except Exception as exc:
        raise Exception(f"PDF extraction failed: {exc}")


# =========================================================
# DOCX TEXT EXTRACTION
# =========================================================

def extract_docx_text(file):
    try:
        document = docx.Document(file)

        text = " ".join(
            paragraph.text for paragraph in document.paragraphs
        )

        return text.strip()

    except Exception as exc:
        raise Exception(f"DOCX extraction failed: {exc}")


# =========================================================
# CLEAN TEXT
# =========================================================

def normalize_text(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


# =========================================================
# REGEX UTILITIES
# =========================================================

def find_first(patterns, text, default="Not detected"):

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE | re.MULTILINE
        )

        if match:
            return normalize_text(match.group(1))

    return default


# =========================================================
# NAME EXTRACTION
# =========================================================

def extract_candidate_name(text):

    blocked_words = {
        "resume",
        "curriculum vitae",
        "software engineer",
        "developer",
        "engineer",
        "profile",
        "cv"
    }

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    for line in lines[:8]:

        candidate = re.split(
            r"\s+\|\s+|,| - ",
            line
        )[0].strip()

        if (
            "@" not in candidate
            and not re.search(r"\d", candidate)
            and 1 < len(candidate.split()) <= 5
            and candidate.lower() not in blocked_words
        ):
            return candidate

    return "Not detected"


# =========================================================
# EMAIL EXTRACTION
# =========================================================

def extract_email(text):

    match = re.search(
        r"[\w.+-]+@[\w-]+\.[\w.-]+",
        text
    )

    return match.group(0) if match else "Not detected"


# =========================================================
# PHONE EXTRACTION
# =========================================================

def extract_phone(text):

    patterns = [
        r"(?:\+91[\-\s]?)?[6-9]\d{9}",
        r"(?:\+\d{1,3}[\s-]?)?\d{10}"
    ]

    for pattern in patterns:

        match = re.search(pattern, text)

        if match:
            return normalize_text(match.group(0))

    return "Not detected"


# =========================================================
# DEGREE EXTRACTION
# =========================================================

def extract_degree(text):

    degree_patterns = [
        r"\b(B\.?Tech|B\.?E|M\.?Tech|M\.?E|BCA|MCA|BSc|MSc|MBA|PhD)[^\n,;]*",
        r"Degree\s*[:\-]\s*([^\n,;]+)",
        r"Education\s*[:\-]\s*([^\n]+)",
    ]

    degree = find_first(degree_patterns, text)

    if degree == "Not detected":
        return degree

    return degree[:80]


# =========================================================
# CGPA EXTRACTION
# =========================================================

def extract_cgpa(text):

    patterns = [
        r"\bcgpa\s*(?:of|:|-)?\s*(\d+(?:\.\d+)?)",
        r"\bgpa\s*(?:of|:|-)?\s*(\d+(?:\.\d+)?)",
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:

            value = min(
                float(match.group(1)),
                10
            )

            return round(value, 2)

    return 7.0


# =========================================================
# EXPERIENCE EXTRACTION
# =========================================================

def extract_experience_years(text):

    patterns = [
        r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s+of\s+experience",
        r"experience\s*(?:of|:|-)?\s*(\d+(?:\.\d+)?)",
    ]

    years = []

    for pattern in patterns:

        matches = re.findall(
            pattern,
            text,
            re.IGNORECASE
        )

        years.extend(float(x) for x in matches)

    return min(
        max(years) if years else 0.0,
        12
    )


# =========================================================
# COUNT ITEMS
# =========================================================

def count_from_text(
    text,
    singular,
    plural=None,
    limit=20
):

    plural = plural or f"{singular}s"

    number_pattern = (
        rf"(\d+)\+?\s+"
        rf"(?:\w+\s+)?"
        rf"(?:{singular}|{plural})\b"
    )

    number_match = re.search(
        number_pattern,
        text,
        re.IGNORECASE
    )

    if number_match:
        return min(int(number_match.group(1)), limit)

    count = len(
        re.findall(
            rf"\b(?:{singular}|{plural})\b",
            text,
            re.IGNORECASE
        )
    )

    return min(count, limit)


# =========================================================
# SKILL PATTERN
# =========================================================

def skill_pattern(skill):

    escaped = re.escape(skill.lower())

    escaped = escaped.replace(
        r"\ ",
        r"\s+"
    )

    return (
        rf"(?<![a-z0-9+#.])"
        rf"{escaped}"
        rf"(?![a-z0-9+#.])"
    )


# =========================================================
# SKILL EXTRACTION
# =========================================================

def extract_skills_from_text(
    text,
    fallback_common=True
):

    lowered = text.lower()

    found = []

    for skill in SKILL_VOCABULARY:

        if re.search(
            skill_pattern(skill),
            lowered
        ):
            found.append(skill)

    if fallback_common:

        common_skills = [
            "Python",
            "SQL",
            "JavaScript",
            "TypeScript",
            "React",
            "Node.js",
            "Flask",
            "Django",
            "Machine Learning",
            "Deep Learning",
            "TensorFlow",
            "PyTorch",
            "NLP",
            "Computer Vision",
            "AWS",
            "Docker",
            "Kubernetes",
            "Git",
            "REST APIs",
            "PostgreSQL",
            "MySQL",
            "MongoDB",
            "HTML",
            "CSS",
            "Power BI",
            "Tableau",
            "Excel"
        ]

        existing = {
            skill.lower()
            for skill in found
        }

        for skill in common_skills:

            if (
                skill.lower() not in existing
                and re.search(
                    skill_pattern(skill),
                    lowered
                )
            ):
                found.append(skill)

    return sorted(set(found), key=str.lower)


# =========================================================
# JOB TITLE EXTRACTION
# =========================================================

def extract_job_title(job_description):

    title = find_first(
        [
            r"(?:job\s*title|role|position)\s*[:\-]\s*([^\n.;]+)",

            r"\b(?:hiring|opening)\s+(?:for\s+)?"
            r"(?:a\s+|an\s+)?"
            r"([A-Za-z ]+"
            r"(?:Engineer|Developer|Analyst|Scientist|Designer|Manager|Intern))"
        ],
        job_description,
        default="Resume Match"
    )

    return title[:80]


# =========================================================
# FEATURE ENGINEERING
# =========================================================

def build_match_features(
    resume_text,
    job_description
):

    clean_resume = normalize_text(resume_text)

    clean_job = normalize_text(
        job_description or DEFAULT_JOB_DESCRIPTION
    )

    candidate_skills = extract_skills_from_text(clean_resume)

    required_skills = extract_skills_from_text(clean_job)

    if not required_skills:
        required_skills = extract_skills_from_text(
            DEFAULT_JOB_DESCRIPTION
        )

    candidate_skill_set = {
        skill.lower()
        for skill in candidate_skills
    }

    matched_skills = [
        skill
        for skill in required_skills
        if skill.lower() in candidate_skill_set
    ]

    missing_skills = [
        skill
        for skill in required_skills
        if skill.lower() not in candidate_skill_set
    ]

    required_count = max(len(required_skills), 1)

    skill_match_percent = round(
        (len(matched_skills) / required_count) * 100,
        2
    )

    parsed_profile = {
        "name": extract_candidate_name(resume_text),
        "email": extract_email(resume_text),
        "phone": extract_phone(resume_text),
        "degree": extract_degree(resume_text),
        "cgpa": extract_cgpa(resume_text),
        "experience_years": extract_experience_years(resume_text),
        "projects_count": count_from_text(
            resume_text,
            "project"
        ),
        "internships_count": count_from_text(
            resume_text,
            "internship",
            limit=10
        ),
        "certifications_count": count_from_text(
            resume_text,
            "certification",
            "certifications"
        ),
        "candidate_skills": candidate_skills,
    }

    combined_text = " ".join([
        clean_resume,
        clean_job,
        parsed_profile["degree"],
        " ".join(candidate_skills),
        " ".join(required_skills),
    ])

    prediction_frame = pd.DataFrame([
        {
            "combined_text": combined_text,
            "cgpa": parsed_profile["cgpa"],
            "experience_years": parsed_profile["experience_years"],
            "projects_count": parsed_profile["projects_count"],
            "internships_count": parsed_profile["internships_count"],
            "certifications_count": parsed_profile["certifications_count"],
            "matched_skills_count": len(matched_skills),
            "missing_skills_count": len(missing_skills),
            "skill_match_percent": skill_match_percent,
        }
    ])

    match_analysis = {
        "required_skills": required_skills,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "matched_skills_count": len(matched_skills),
        "missing_skills_count": len(missing_skills),
        "skill_match_percent": skill_match_percent,
    }

    return (
        prediction_frame,
        parsed_profile,
        match_analysis
    )


# =========================================================
# ATS SCORE
# =========================================================

def calculate_ats_score(
    parsed_profile,
    match_analysis
):

    skill_score = match_analysis["skill_match_percent"]

    experience_score = min(
        (parsed_profile["experience_years"] / 3) * 100,
        100
    )

    project_score = min(
        (parsed_profile["projects_count"] / 5) * 100,
        100
    )

    education_score = min(
        (parsed_profile["cgpa"] / 10) * 100,
        100
    )

    certification_score = min(
        (parsed_profile["certifications_count"] / 3) * 100,
        100
    )

    ats_score = (
        skill_score * 0.50
        + experience_score * 0.18
        + project_score * 0.12
        + education_score * 0.10
        + certification_score * 0.10
    )

    return {
        "score": round(ats_score, 2),
        "weights": {
            "Skill Match": 50,
            "Experience": 18,
            "Projects": 12,
            "Education": 10,
            "Certifications": 10,
        },
        "breakdown": {
            "Skill Match": round(skill_score, 2),
            "Experience": round(experience_score, 2),
            "Projects": round(project_score, 2),
            "Education": round(education_score, 2),
            "Certifications": round(certification_score, 2),
        },
    }



# =========================================================
# HOME ROUTE
# =========================================================

@app.route("/")
def home():
    return render_template("index.html")


# =========================================================
# UPLOAD ROUTE
# =========================================================

@app.route("/upload_resume", methods=["POST"])
def upload_resume():

    try:

        if "resume" not in request.files:
            return jsonify({
                "error": "No file uploaded"
            }), 400

        file = request.files["resume"]

        if file.filename == "":
            return jsonify({
                "error": "No selected file"
            }), 400

        filename = secure_filename(file.filename)

        allowed_extensions = (".pdf", ".docx")

        if not filename.lower().endswith(allowed_extensions):
            return jsonify({
                "error": "Only PDF and DOCX supported"
            }), 400

        save_path = os.path.join(
            app.config["UPLOAD_FOLDER"],
            filename
        )

        file.save(save_path)

        with open(save_path, "rb") as saved_file:

            if filename.endswith(".pdf"):
                text = extract_pdf_text(saved_file)

            else:
                text = extract_docx_text(saved_file)

        if not text.strip():
            return jsonify({
                "error": "No readable text found"
            }), 400

        job_description = request.form.get(
            "job_description",
            DEFAULT_JOB_DESCRIPTION
        )

        (
            input_data,
            parsed_profile,
            match_analysis
        ) = build_match_features(
            text,
            job_description
        )

        ats_score = calculate_ats_score(
            parsed_profile,
            match_analysis
        )

        prediction = int(
            model.predict(input_data)[0]
        )

        if hasattr(model, "predict_proba"):

            probability = float(
                model.predict_proba(input_data)[0][1]
            )

        else:
            probability = 0.5

        result = {
            "prediction": prediction,

            "match_probability": round(
                probability * 100,
                2
            ),

            "ats_score": ats_score,

            "parsed_profile": parsed_profile,

            "match_analysis": match_analysis,

            "detected_features": {
                "CGPA": parsed_profile["cgpa"],

                "ExperienceYears":
                    parsed_profile["experience_years"],

                "ProjectsCount":
                    parsed_profile["projects_count"],

                "InternshipsCount":
                    parsed_profile["internships_count"],

                "CertificationsCount":
                    parsed_profile["certifications_count"],

                "SkillMatchPercent":
                    match_analysis["skill_match_percent"],

                "MatchedSkills":
                    match_analysis["matched_skills_count"],

                "MissingSkills":
                    match_analysis["missing_skills_count"],
            },

            "resume_preview": text[:500]
        }

        return jsonify(result)

    except Exception as exc:

        return jsonify({
            "error": f"Upload failed: {exc}"
        }), 500


# =========================================================
# START SERVER
# =========================================================

if __name__ == "__main__":
    app.run(debug=True)


