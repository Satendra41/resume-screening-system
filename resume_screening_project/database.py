import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'resume_screening.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # Users table (HR + Candidates)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('hr', 'candidate')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Jobs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            department TEXT NOT NULL,
            description TEXT,
            required_skills TEXT NOT NULL,
            experience TEXT,
            status TEXT DEFAULT 'Open',
            posted_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (posted_by) REFERENCES users(id)
        )
    ''')

    # Applications / Candidates table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_name TEXT NOT NULL,
            candidate_email TEXT NOT NULL,
            phone TEXT,
            job_id INTEGER NOT NULL,
            resume_filename TEXT,
            extracted_skills TEXT,
            match_score REAL DEFAULT 0,
            status TEXT DEFAULT 'Review',
            applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (job_id) REFERENCES jobs(id)
        )
    ''')

    conn.commit()

    # Seed demo data
    seed_demo_data(cursor, conn)
    conn.close()
    print("Database initialized successfully.")

def seed_demo_data(cursor, conn):
    # Seed HR user
    cursor.execute("SELECT id FROM users WHERE email = 'hr@company.com'")
    if not cursor.fetchone():
        cursor.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                       ('HR Admin', 'hr@company.com', 'password', 'hr'))

    # Seed Candidate user
    cursor.execute("SELECT id FROM users WHERE email = 'candidate@email.com'")
    if not cursor.fetchone():
        cursor.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                       ('Demo Candidate', 'candidate@email.com', 'password', 'candidate'))

    # Seed Jobs
    cursor.execute("SELECT COUNT(*) as cnt FROM jobs")
    if cursor.fetchone()['cnt'] == 0:
        jobs = [
            ('ML Engineer', 'Data Science', 'Build and deploy ML models.', 'Python,TensorFlow,NLP,scikit-learn', '1-3 years', 'Open'),
            ('Backend Developer', 'Engineering', 'Develop REST APIs.', 'Django,REST API,PostgreSQL,Python', '1-3 years', 'Open'),
            ('Frontend Developer', 'Engineering', 'Build responsive UIs.', 'HTML,CSS,JavaScript,React', '0-1 years', 'Closed'),
            ('Data Analyst', 'Data Science', 'Analyze and visualize data.', 'SQL,Excel,Power BI,Python', '0-1 years', 'Open'),
            ('DevOps Engineer', 'Engineering', 'Manage CI/CD pipelines.', 'Docker,Kubernetes,AWS,CI/CD', '3-5 years', 'Closed'),
            ('UI/UX Designer', 'Design', 'Design user interfaces.', 'Figma,Prototyping,User Research,CSS', '1-3 years', 'Open'),
        ]
        cursor.executemany(
            "INSERT INTO jobs (title, department, description, required_skills, experience, status) VALUES (?,?,?,?,?,?)",
            jobs
        )

    # Seed Applications
    cursor.execute("SELECT COUNT(*) as cnt FROM applications")
    if cursor.fetchone()['cnt'] == 0:
        apps = [
            ('Ananya Singh',  'ananya@email.com',  '+91 9001', 1, 'ananya_resume.pdf',  'Python,TensorFlow,NLP',      92, 'Shortlisted'),
            ('Priya Nair',    'priya@email.com',    '+91 9002', 1, 'priya_resume.pdf',   'Python,scikit-learn,ML',     85, 'Shortlisted'),
            ('Rohit Mehta',   'rohit@email.com',    '+91 9003', 2, 'rohit_resume.pdf',   'Django,PostgreSQL,REST',     78, 'Review'),
            ('Sneha Rao',     'sneha@email.com',    '+91 9004', 4, 'sneha_resume.pdf',   'SQL,Python,Excel',           68, 'Review'),
            ('Vikram Das',    'vikram@email.com',   '+91 9005', 2, 'vikram_resume.pdf',  'Python,Flask,MySQL',         72, 'Review'),
            ('Karan Joshi',   'karan@email.com',    '+91 9006', 3, 'karan_resume.pdf',   'HTML,CSS,JS',                55, 'Rejected'),
            ('Divya Kumar',   'divya@email.com',    '+91 9007', 4, 'divya_resume.pdf',   'Power BI,SQL,R',             80, 'Shortlisted'),
            ('Arjun Sharma',  'arjun@email.com',    '+91 9008', 1, 'arjun_resume.pdf',   'PyTorch,CV,Python',          88, 'Shortlisted'),
        ]
        cursor.executemany(
            "INSERT INTO applications (candidate_name, candidate_email, phone, job_id, resume_filename, extracted_skills, match_score, status) VALUES (?,?,?,?,?,?,?,?)",
            apps
        )

    conn.commit()

if __name__ == '__main__':
    init_db()
