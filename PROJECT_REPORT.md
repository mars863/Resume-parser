# AI Resume Screening System Report

## 1. Project Overview

The AI Resume Screening System is a web-based application that analyzes candidate resumes against a target job description. The system extracts resume information, detects candidate skills, compares them with required job skills, and predicts whether the candidate is suitable for the role.

The project includes:

- Resume upload support for PDF and DOCX files
- Job description input
- Resume text extraction
- Candidate profile parsing
- Skill matching
- Machine learning-based screening prediction
- Modern Bootstrap UI with Three.js visual effects

## 2. Objective

The objective of this project is to automate the initial resume screening process by:

- Extracting useful information from resumes
- Comparing resume skills with job requirements
- Calculating skill match percentage
- Predicting candidate selection suitability
- Displaying parsed details in a clear dashboard

This helps reduce manual effort in shortlisting candidates.

## 3. Dataset

The final model was trained using:

`resume_screening_dataset_3000.csv`

Dataset size:

- Total rows: 3000
- Selected candidates: 1500
- Rejected candidates: 1500

The dataset is balanced and contains no missing values.

### Dataset Columns

- `resume_text`
- `job_title`
- `job_description`
- `required_skills`
- `candidate_skills`
- `degree`
- `cgpa`
- `experience_years`
- `projects_count`
- `internships_count`
- `certifications_count`
- `matched_skills_count`
- `missing_skills_count`
- `skill_match_percent`
- `selected`

## 4. Data Processing

The system processes resumes by extracting text from uploaded files.

PDF files are processed using:

- `PyPDF2` or `pypdf`

DOCX files are processed using:

- `python-docx`

After text extraction, the backend parses:

- Candidate name
- Email address
- Phone number
- Degree
- CGPA
- Years of experience
- Project count
- Internship count
- Certification count
- Candidate skills

The job description is also analyzed to extract required skills.

## 5. Feature Engineering

The model uses both text and numeric features.

### Text Features

The following fields are combined into one text feature:

- Resume text
- Job title
- Job description
- Required skills
- Candidate skills
- Degree

TF-IDF vectorization is applied to the combined text.

### Numeric Features

The following numeric features are used:

- CGPA
- Experience years
- Projects count
- Internships count
- Certifications count
- Matched skills count
- Missing skills count
- Skill match percentage

## 6. Model Used

The final model is a machine learning pipeline.

Pipeline:

1. `TfidfVectorizer` for text features
2. `StandardScaler` for numeric features
3. `LogisticRegression` classifier

The trained model is saved in:

`model.pkl`

The model artifact also stores:

- Skill vocabulary
- Numeric feature columns
- Text feature columns

## 7. Model Performance

The model was evaluated using train-test split and cross-validation.

Results:

- Cross-validation accuracy: 100%
- Cross-validation AUC: 100%
- Test accuracy: 100%
- Test AUC: 100%

Confusion matrix:

```text
[[300,   0],
 [  0, 300]]
```

### Important Note

The dataset is highly rule-driven. The very high accuracy is mainly because the labels are strongly related to skill matching features such as:

- `skill_match_percent`
- `matched_skills_count`
- `missing_skills_count`

This is suitable for a project demonstration, but real-world production accuracy would require real hiring data.

## 8. Backend Implementation

The backend is built with Flask.

Main file:

`app.py`

Main route:

`/upload_resume`

The API accepts:

- Resume file
- Job description text

The API returns:

- Prediction
- Match probability
- Parsed candidate profile
- Matched skills
- Missing skills
- Skill match percentage
- Detected features
- Resume preview

## 9. Frontend Implementation

The frontend is built using:

- HTML
- CSS
- Bootstrap 5
- Bootstrap Icons
- JavaScript
- Three.js
- TypeScript

Main template:

`templates/index.html`

The UI includes:

- Dark glass-style design
- Resume upload field
- Job description input
- 3D animated background objects
- Parsed profile section
- Detected features section
- Matched skills section
- Missing skills section
- Resume preview section

Three.js source:

`static/js/resume3d.ts`

Compiled JavaScript:

`static/js/resume3d.js`

## 10. Application Workflow

1. User enters or pastes a job description.
2. User uploads a resume in PDF or DOCX format.
3. Flask extracts resume text.
4. The system parses candidate details.
5. Required skills are extracted from the job description.
6. Candidate skills are compared with required skills.
7. Match percentage is calculated.
8. The trained model predicts candidate suitability.
9. Results are displayed on the dashboard.

## 11. Testing and Verification

The system was cross-checked using:

- Python syntax compilation
- Flask route validation
- Model training metrics
- Browser UI validation with Playwright
- Live DOCX upload test

Verified:

- Flask app starts successfully
- `/upload_resume` returns valid JSON
- DOCX upload works
- UI loads without JavaScript errors
- No horizontal overflow in browser layout
- Model predicts using the new dataset format

## 12. Current Limitations

- Dataset is synthetic or rule-driven
- Accuracy may be lower on real-world resumes
- Resume parsing is regex-based
- PDF extraction may fail on scanned resumes
- The system does not perform OCR
- The model depends heavily on skill matching

## 13. Future Improvements

Possible improvements include:

- Use real resume and hiring decision data
- Add OCR support for scanned PDF resumes
- Add job-role-specific scoring
- Use transformer embeddings for resume-job similarity
- Add admin dashboard for uploaded candidates
- Store screening history in a database
- Add downloadable PDF reports
- Add explainability for why a candidate was selected or rejected

## 14. Conclusion

The AI Resume Screening System successfully demonstrates automated resume parsing and job-based candidate screening. It extracts important candidate information, compares skills with job requirements, and predicts suitability using a trained machine learning model.

The final version is suitable for a strong academic or portfolio project. For production-level hiring use, the system should be trained and validated using real-world hiring data.
