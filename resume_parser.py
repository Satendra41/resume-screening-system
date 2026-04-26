import re

# Common skills keyword bank
SKILLS_BANK = [
    # Programming Languages
    'python', 'java', 'javascript', 'c++', 'c#', 'r', 'sql', 'php', 'ruby', 'swift', 'kotlin', 'go',
    # Web
    'html', 'css', 'react', 'angular', 'vue', 'node', 'flask', 'django', 'rest api', 'fastapi',
    # Data / ML
    'machine learning', 'deep learning', 'nlp', 'tensorflow', 'pytorch', 'scikit-learn', 'keras',
    'pandas', 'numpy', 'matplotlib', 'opencv', 'computer vision',
    # Data Analysis
    'excel', 'power bi', 'tableau', 'sql', 'mysql', 'postgresql', 'mongodb',
    # DevOps / Cloud
    'docker', 'kubernetes', 'aws', 'azure', 'gcp', 'ci/cd', 'git', 'linux',
    # Design
    'figma', 'photoshop', 'illustrator', 'prototyping', 'user research', 'wireframing',
]

def extract_text_from_file(filepath):
    """Extract raw text from uploaded resume (PDF or DOCX)."""
    text = ""
    try:
        if filepath.endswith('.pdf'):
            import pdfplumber
            with pdfplumber.open(filepath) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        elif filepath.endswith('.docx'):
            import docx
            doc = docx.Document(filepath)
            for para in doc.paragraphs:
                text += para.text + "\n"
        else:
            # Try reading as plain text
            with open(filepath, 'r', errors='ignore') as f:
                text = f.read()
    except Exception as e:
        print(f"Error extracting text: {e}")
        text = ""
    return text.lower()

def extract_skills(text):
    """Match resume text against skills bank."""
    text = text.lower()
    found = []
    for skill in SKILLS_BANK:
        if skill in text:
            found.append(skill.title())
    return list(set(found))

def calculate_match_score(resume_skills, job_required_skills_str):
    """
    Score how well resume skills match the job requirements.
    Returns a score between 0 and 100.
    """
    if not job_required_skills_str or not resume_skills:
        return 0

    job_skills = [s.strip().lower() for s in job_required_skills_str.split(',')]
    resume_skills_lower = [s.lower() for s in resume_skills]

    matched = 0
    for js in job_skills:
        for rs in resume_skills_lower:
            if js in rs or rs in js:
                matched += 1
                break

    if len(job_skills) == 0:
        return 0

    base_score = (matched / len(job_skills)) * 100

    # Bonus: extra skills beyond required (up to 10 bonus points)
    extra = len(resume_skills) - matched
    bonus = min(extra * 2, 10)

    final_score = min(round(base_score + bonus), 100)
    return final_score

def parse_resume(filepath, job_required_skills_str):
    """
    Full pipeline: extract text → find skills → calculate score.
    Returns dict with skills list and match score.
    """
    text = extract_text_from_file(filepath)

    if not text.strip():
        # Fallback: file couldn't be parsed, return minimal result
        return {
            'extracted_skills': [],
            'match_score': 0,
            'note': 'Could not extract text from resume.'
        }

    skills = extract_skills(text)
    score = calculate_match_score(skills, job_required_skills_str)

    return {
        'extracted_skills': skills,
        'match_score': score,
        'note': 'Parsed successfully.'
    }
