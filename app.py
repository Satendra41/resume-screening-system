from flask import Flask, request, jsonify, session, send_from_directory
from flask_cors import CORS
import os
from database import get_db, init_db
from resume_parser import parse_resume
from werkzeug.utils import secure_filename

app = Flask(__name__, static_folder='static')
app.secret_key = 'resumeai-secret-key-2024'
CORS(app, supports_credentials=True)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
ALLOWED_EXTENSIONS = {'pdf', 'docx', 'txt'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB max

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ─────────────────────────────────────────────
#  Serve Frontend
# ─────────────────────────────────────────────
@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

# ─────────────────────────────────────────────
#  AUTH ROUTES
# ─────────────────────────────────────────────
@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email', '').strip()
    password = data.get('password', '').strip()

    if not email or not password:
        return jsonify({'error': 'Email and password required'}), 400

    db = get_db()
    user = db.execute(
        'SELECT * FROM users WHERE email = ? AND password = ?', (email, password)
    ).fetchone()
    db.close()

    if not user:
        return jsonify({'error': 'Invalid email or password'}), 401

    session['user_id'] = user['id']
    session['user_role'] = user['role']
    session['user_name'] = user['name']

    return jsonify({
        'message': 'Login successful',
        'user': {
            'id': user['id'],
            'name': user['name'],
            'email': user['email'],
            'role': user['role']
        }
    })

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Logged out'})

@app.route('/api/me', methods=['GET'])
def me():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    return jsonify({
        'id': session['user_id'],
        'name': session['user_name'],
        'role': session['user_role']
    })

# ─────────────────────────────────────────────
#  JOBS ROUTES
# ─────────────────────────────────────────────
@app.route('/api/jobs', methods=['GET'])
def get_jobs():
    db = get_db()
    jobs = db.execute('SELECT * FROM jobs ORDER BY created_at DESC').fetchall()
    db.close()
    return jsonify([dict(j) for j in jobs])

@app.route('/api/jobs', methods=['POST'])
def create_job():
    if session.get('user_role') != 'hr':
        return jsonify({'error': 'HR access only'}), 403

    data = request.get_json()
    title = data.get('title', '').strip()
    if not title:
        return jsonify({'error': 'Job title is required'}), 400

    db = get_db()
    db.execute(
        'INSERT INTO jobs (title, department, description, required_skills, experience, status, posted_by) VALUES (?,?,?,?,?,?,?)',
        (title, data.get('department',''), data.get('description',''),
         data.get('required_skills',''), data.get('experience',''), 'Open', session.get('user_id'))
    )
    db.commit()
    job = db.execute('SELECT * FROM jobs ORDER BY id DESC LIMIT 1').fetchone()
    db.close()
    return jsonify(dict(job)), 201

@app.route('/api/jobs/<int:job_id>', methods=['PATCH'])
def update_job_status(job_id):
    if session.get('user_role') != 'hr':
        return jsonify({'error': 'HR access only'}), 403

    data = request.get_json()
    status = data.get('status')
    if status not in ('Open', 'Closed'):
        return jsonify({'error': 'Invalid status'}), 400

    db = get_db()
    db.execute('UPDATE jobs SET status = ? WHERE id = ?', (status, job_id))
    db.commit()
    db.close()
    return jsonify({'message': 'Job updated'})

@app.route('/api/jobs/<int:job_id>', methods=['DELETE'])
def delete_job(job_id):
    if session.get('user_role') != 'hr':
        return jsonify({'error': 'HR access only'}), 403
    db = get_db()
    db.execute('DELETE FROM jobs WHERE id = ?', (job_id,))
    db.commit()
    db.close()
    return jsonify({'message': 'Job deleted'})

# ─────────────────────────────────────────────
#  APPLICATIONS / CANDIDATES ROUTES
# ─────────────────────────────────────────────
@app.route('/api/applications', methods=['GET'])
def get_applications():
    job_id = request.args.get('job_id')
    status = request.args.get('status')

    query = '''
        SELECT a.*, j.title as job_title, j.required_skills
        FROM applications a
        JOIN jobs j ON a.job_id = j.id
        WHERE 1=1
    '''
    params = []
    if job_id:
        query += ' AND a.job_id = ?'
        params.append(job_id)
    if status:
        query += ' AND a.status = ?'
        params.append(status)
    query += ' ORDER BY a.match_score DESC'

    db = get_db()
    apps = db.execute(query, params).fetchall()
    db.close()
    return jsonify([dict(a) for a in apps])

@app.route('/api/applications/<int:app_id>/status', methods=['PATCH'])
def update_application_status(app_id):
    if session.get('user_role') != 'hr':
        return jsonify({'error': 'HR access only'}), 403

    data = request.get_json()
    status = data.get('status')
    if status not in ('Shortlisted', 'Review', 'Rejected'):
        return jsonify({'error': 'Invalid status'}), 400

    db = get_db()
    db.execute('UPDATE applications SET status = ? WHERE id = ?', (status, app_id))
    db.commit()
    db.close()
    return jsonify({'message': 'Status updated'})

# ─────────────────────────────────────────────
#  RESUME UPLOAD + PARSING
# ─────────────────────────────────────────────
@app.route('/api/apply', methods=['POST'])
def apply():
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip()
    phone = request.form.get('phone', '').strip()
    job_id = request.form.get('job_id', '').strip()

    if not name or not email or not job_id:
        return jsonify({'error': 'Name, email and job are required'}), 400

    # Get job details for skill matching
    db = get_db()
    job = db.execute('SELECT * FROM jobs WHERE id = ?', (job_id,)).fetchone()
    if not job:
        db.close()
        return jsonify({'error': 'Job not found'}), 404

    resume_filename = None
    extracted_skills = []
    match_score = 0

    # Handle file upload
    if 'resume' in request.files:
        file = request.files['resume']
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(f"{email.replace('@','_')}_{file.filename}")
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            resume_filename = filename

            # Parse resume and calculate score
            result = parse_resume(filepath, job['required_skills'])
            extracted_skills = result['extracted_skills']
            match_score = result['match_score']

    skills_str = ','.join(extracted_skills)

    db.execute(
        'INSERT INTO applications (candidate_name, candidate_email, phone, job_id, resume_filename, extracted_skills, match_score, status) VALUES (?,?,?,?,?,?,?,?)',
        (name, email, phone, job_id, resume_filename, skills_str, match_score, 'Review')
    )
    db.commit()
    app_id = db.execute('SELECT last_insert_rowid() as id').fetchone()['id']
    db.close()

    return jsonify({
        'message': 'Application submitted successfully',
        'application_id': f'APP-{app_id:05d}',
        'match_score': match_score,
        'extracted_skills': extracted_skills
    }), 201

# ─────────────────────────────────────────────
#  DASHBOARD STATS
# ─────────────────────────────────────────────
@app.route('/api/stats', methods=['GET'])
def get_stats():
    db = get_db()
    total_jobs = db.execute('SELECT COUNT(*) as c FROM jobs').fetchone()['c']
    open_jobs = db.execute("SELECT COUNT(*) as c FROM jobs WHERE status='Open'").fetchone()['c']
    total_apps = db.execute('SELECT COUNT(*) as c FROM applications').fetchone()['c']
    shortlisted = db.execute("SELECT COUNT(*) as c FROM applications WHERE status='Shortlisted'").fetchone()['c']
    avg_score = db.execute('SELECT AVG(match_score) as avg FROM applications').fetchone()['avg'] or 0

    # Applications per job
    by_job = db.execute('''
        SELECT j.title, COUNT(a.id) as count
        FROM jobs j LEFT JOIN applications a ON j.id = a.job_id
        GROUP BY j.id
    ''').fetchall()

    db.close()
    return jsonify({
        'total_jobs': total_jobs,
        'open_jobs': open_jobs,
        'total_applications': total_apps,
        'shortlisted': shortlisted,
        'avg_score': round(avg_score, 1),
        'applications_by_job': [dict(r) for r in by_job]
    })

if __name__ == '__main__':
    import os
    init_db()
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('RENDER') is None  # debug off on Render
    print(f"\n✅ ResumeAI backend running on port {port}\n")
    app.run(debug=debug, host='0.0.0.0', port=port)
