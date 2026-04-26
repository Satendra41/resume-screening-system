# AI Resume Screening System — Setup Guide

## Project Structure
```
resume_screening/
├── app.py              # Flask backend (all API routes)
├── database.py         # SQLite database setup & seed data
├── resume_parser.py    # Resume text extraction & AI scoring
├── index.html          # Frontend (open this in browser)
├── requirements.txt    # Python dependencies
├── uploads/            # Uploaded resumes stored here
└── resume_screening.db # SQLite database (auto-created)
```

## Setup Steps

### 1. Install Python dependencies
Open a terminal in the project folder and run:
```
pip install -r requirements.txt
```

### 2. Run the backend
```
python app.py
```
You should see:
```
✅ ResumeAI backend running at http://localhost:5000
```

### 3. Open the frontend
Open `index.html` in your browser (double-click it), OR go to:
```
http://localhost:5000
```

## Demo Login Credentials
| Role      | Email                   | Password |
|-----------|-------------------------|----------|
| HR Admin  | hr@company.com          | password |
| Candidate | candidate@email.com     | password |

## API Endpoints
| Method | Route                          | Description              |
|--------|-------------------------------|--------------------------|
| POST   | /api/login                    | Login                    |
| POST   | /api/logout                   | Logout                   |
| GET    | /api/jobs                     | Get all jobs             |
| POST   | /api/jobs                     | Create job (HR only)     |
| PATCH  | /api/jobs/<id>                | Update job status        |
| GET    | /api/applications             | Get all applications     |
| PATCH  | /api/applications/<id>/status | Update candidate status  |
| POST   | /api/apply                    | Submit resume            |
| GET    | /api/stats                    | Dashboard stats          |

## How Resume Scoring Works
1. Candidate uploads PDF/DOCX resume
2. Text is extracted using `pdfplumber` (PDF) or `python-docx` (DOCX)
3. Skills are matched against a keyword bank (Python, TensorFlow, SQL, etc.)
4. Match score = (matched skills / required skills) × 100
5. Score is stored in database and shown on HR Dashboard
