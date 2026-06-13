import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///jobs.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'employer' or 'candidate'
    name = db.Column(db.String(100), nullable=False)
    company_name = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    jobs = db.relationship('Job', backref='employer', lazy=True, cascade='all, delete-orphan')
    applications = db.relationship('Application', backref='candidate', lazy=True, cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    company = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    job_type = db.Column(db.String(50), nullable=False)  # Full-time, Part-time, Contract, Remote
    salary = db.Column(db.String(50))
    description = db.Column(db.Text, nullable=False)
    requirements = db.Column(db.Text)
    employer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    applications = db.relationship('Application', backref='job', lazy=True, cascade='all, delete-orphan')

class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'), nullable=False)
    candidate_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    cover_letter = db.Column(db.Text)
    resume_filename = db.Column(db.String(200))
    applied_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='pending')  # pending, reviewed, accepted, rejected

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Routes
@app.route('/')
def index():
    query = request.args.get('q', '')
    location = request.args.get('location', '')
    job_type = request.args.get('type', '')
    
    jobs_query = Job.query.filter_by(is_active=True)
    
    if query:
        jobs_query = jobs_query.filter(
            db.or_(
                Job.title.ilike(f'%{query}%'),
                Job.company.ilike(f'%{query}%'),
                Job.description.ilike(f'%{query}%')
            )
        )
    if location:
        jobs_query = jobs_query.filter(Job.location.ilike(f'%{location}%'))
    if job_type:
        jobs_query = jobs_query.filter(Job.job_type == job_type)
    
    jobs = jobs_query.order_by(Job.created_at.desc()).all()
    
    return render_template('index.html', jobs=jobs, query=query, location=location, job_type=job_type)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email'].lower().strip()
        password = request.form['password']
        name = request.form['name'].strip()
        role = request.form['role']
        company_name = request.form.get('company_name', '').strip()
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'error')
            return redirect(url_for('register'))
        
        user = User(email=email, name=name, role=role, company_name=company_name if role == 'employer' else None)
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        login_user(user)
        flash('Account created successfully!', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].lower().strip()
        password = request.form['password']
        
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        else:
            flash('Invalid email or password', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'employer':
        jobs = Job.query.filter_by(employer_id=current_user.id).order_by(Job.created_at.desc()).all()
        total_applications = Application.query.join(Job).filter(Job.employer_id == current_user.id).count()
        return render_template('dashboard_employer.html', jobs=jobs, total_applications=total_applications)
    else:
        applications = Application.query.filter_by(candidate_id=current_user.id).order_by(Application.applied_at.desc()).all()
        return render_template('dashboard_candidate.html', applications=applications)

@app.route('/employer/post', methods=['GET', 'POST'])
@login_required
def post_job():
    if current_user.role != 'employer':
        abort(403)
    
    if request.method == 'POST':
        job = Job(
            title=request.form['title'].strip(),
            company=current_user.company_name or request.form['company'].strip(),
            location=request.form['location'].strip(),
            job_type=request.form['job_type'],
            salary=request.form.get('salary', '').strip(),
            description=request.form['description'].strip(),
            requirements=request.form.get('requirements', '').strip(),
            employer_id=current_user.id
        )
        db.session.add(job)
        db.session.commit()
        flash('Job posted successfully!', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('post_job.html')

@app.route('/employer/job/<int:job_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_job(job_id):
    job = Job.query.get_or_404(job_id)
    if job.employer_id != current_user.id:
        abort(403)
    
    if request.method == 'POST':
        job.title = request.form['title'].strip()
        job.location = request.form['location'].strip()
        job.job_type = request.form['job_type']
        job.salary = request.form.get('salary', '').strip()
        job.description = request.form['description'].strip()
        job.requirements = request.form.get('requirements', '').strip()
        job.is_active = 'is_active' in request.form
        
        db.session.commit()
        flash('Job updated!', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('post_job.html', job=job, edit_mode=True)

@app.route('/employer/job/<int:job_id>/delete', methods=['POST'])
@login_required
def delete_job(job_id):
    job = Job.query.get_or_404(job_id)
    if job.employer_id != current_user.id:
        abort(403)
    
    db.session.delete(job)
    db.session.commit()
    flash('Job deleted', 'success')
    return redirect(url_for('dashboard'))

@app.route('/employer/job/<int:job_id>/applications')
@login_required
def view_applications(job_id):
    job = Job.query.get_or_404(job_id)
    if job.employer_id != current_user.id:
        abort(403)
    
    applications = Application.query.filter_by(job_id=job_id).order_by(Application.applied_at.desc()).all()
    return render_template('applications.html', job=job, applications=applications)

@app.route('/job/<int:job_id>')
def job_detail(job_id):
    job = Job.query.get_or_404(job_id)
    has_applied = False
    if current_user.is_authenticated and current_user.role == 'candidate':
        has_applied = Application.query.filter_by(job_id=job_id, candidate_id=current_user.id).first() is not None
    
    return render_template('job_detail.html', job=job, has_applied=has_applied)

@app.route('/job/<int:job_id>/apply', methods=['GET', 'POST'])
@login_required
def apply_job(job_id):
    if current_user.role != 'candidate':
        flash('Only candidates can apply for jobs', 'error')
        return redirect(url_for('job_detail', job_id=job_id))
    
    job = Job.query.get_or_404(job_id)
    
    # Check if already applied
    existing = Application.query.filter_by(job_id=job_id, candidate_id=current_user.id).first()
    if existing:
        flash('You have already applied for this job', 'info')
        return redirect(url_for('job_detail', job_id=job_id))
    
    if request.method == 'POST':
        cover_letter = request.form.get('cover_letter', '').strip()
        resume_file = request.files.get('resume')
        
        filename = None
        if resume_file and resume_file.filename and allowed_file(resume_file.filename):
            filename = f"{current_user.id}_{datetime.utcnow().timestamp()}_{secure_filename(resume_file.filename)}"
            resume_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            resume_file.save(resume_path)
        
        application = Application(
            job_id=job_id,
            candidate_id=current_user.id,
            cover_letter=cover_letter,
            resume_filename=filename
        )
        
        db.session.add(application)
        db.session.commit()
        flash('Application submitted successfully!', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('apply.html', job=job)

@app.route('/uploads/<filename>')
@login_required
def uploaded_file(filename):
    # Only employers can view resumes, and only for their jobs
    app_path = Application.query.filter_by(resume_filename=filename).first()
    if not app_path:
        abort(404)
    
    job = Job.query.get(app_path.job_id)
    if current_user.role == 'employer' and job.employer_id == current_user.id:
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    elif current_user.id == app_path.candidate_id:
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    else:
        abort(403)

@app.route('/application/<int:app_id>/status', methods=['POST'])
@login_required
def update_application_status(app_id):
    application = Application.query.get_or_404(app_id)
    job = Job.query.get(application.job_id)
    
    if job.employer_id != current_user.id:
        abort(403)
    
    new_status = request.form.get('status')
    if new_status in ['pending', 'reviewed', 'accepted', 'rejected']:
        application.status = new_status
        db.session.commit()
        flash('Status updated', 'success')
    
    return redirect(url_for('view_applications', job_id=job.id))

# Initialize DB and sample data
def init_db():
    with app.app_context():
        db.create_all()
        
        # Add sample data if empty
        if User.query.count() == 0:
            # Sample employer
            emp = User(email='employer@demo.com', name='Sarah Chen', role='employer', company_name='TechCorp Inc')
            emp.set_password('demo123')
            
            # Sample candidate
            cand = User(email='candidate@demo.com', name='Alex Rivera', role='candidate')
            cand.set_password('demo123')
            
            db.session.add_all([emp, cand])
            db.session.commit()
            
            # Sample jobs
            jobs = [
                Job(title='Senior Python Developer', company='TechCorp Inc', location='San Francisco, CA', 
                    job_type='Full-time', salary='$120k - $160k',
                    description='We are looking for an experienced Python developer to join our backend team. You will build scalable APIs and work with modern cloud infrastructure.',
                    requirements='5+ years Python, Flask/Django, PostgreSQL, AWS, Docker', employer_id=emp.id),
                Job(title='Product Designer', company='TechCorp Inc', location='Remote',
                    job_type='Full-time', salary='$90k - $130k',
                    description='Design beautiful, intuitive interfaces for our SaaS platform. Work closely with product and engineering.',
                    requirements='Figma, 3+ years product design, portfolio required', employer_id=emp.id),
                Job(title='Marketing Intern', company='TechCorp Inc', location='New York, NY',
                    job_type='Part-time', salary='$25/hr',
                    description='Support our marketing team with content creation, social media, and campaign analysis.',
                    requirements='Currently enrolled, excellent writing skills', employer_id=emp.id),
            ]
            db.session.add_all(jobs)
            db.session.commit()

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)