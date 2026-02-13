from flask import Flask, render_template, url_for, flash, redirect, request
from flask_login import UserMixin, login_user, current_user, logout_user, login_required
# from flask_bcrypt import Bcrypt # Optional: Add bcrypt for password hashing later if requested, using plain/werkzeug for simplicity first or just implement hashing.
# Using werkzeug.security for built-in hashing
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
from extensions import db, login_manager

app = Flask(__name__, template_folder='../frontend/templates', static_folder='../frontend/static')
app.config.from_object(Config)

db.init_app(app)
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

# Import models AFTER db initialization to avoid circular imports, 
# but models.py imports db from app, so we need to be careful.
# Common pattern: 
# 1. Create db in extensions.py (or similar)
# 2. Import db in app.py and models.py
# For this simple app, I'll put models in models.py and import them here.
# However, models.py needs `db`. 
# To fix circular import: I'll define db here, and models will import it.
# BUT models need to be imported *after* db is creation.

from models import User, Student, Teacher, Marks, GroupChoice

@app.route("/")
@app.route("/home")
def home():
    return render_template('home.html')

@app.route("/login", methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    
    # Mock login logic for now
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            if user.role != role:
                 flash(f'Login successful but role mismatch. logged in as {user.role}', 'warning')

            login_user(user)
            next_page = request.args.get('next')
            if user.role == 'admin':
                return redirect(next_page) if next_page else redirect(url_for('admin_dashboard'))
            elif user.role == 'teacher':
                return redirect(next_page) if next_page else redirect(url_for('teacher_dashboard'))
            elif user.role == 'student':
                return redirect(next_page) if next_page else redirect(url_for('student_dashboard'))
            else:
                 return redirect(url_for('home'))
        else:
            flash('Login Unsuccessful. Please check username and password', 'danger')
            
    return render_template('login.html')

@app.route("/logout")
def logout():
    logout_user()
    return redirect(url_for('home'))

@app.route("/dashboard/admin")
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        flash('Access Denied', 'danger')
        return redirect(url_for('home'))
    return render_template('dashboard/admin.html')

@app.route("/dashboard/teacher")
@login_required
def teacher_dashboard():
    if current_user.role != 'teacher':
        flash('Access Denied', 'danger')
        return redirect(url_for('home'))
    return render_template('dashboard/teacher.html')

# Student Routes

@app.route("/dashboard/student")
@login_required
def student_dashboard():
    if current_user.role != 'student':
        flash('Access Denied', 'danger')
        return redirect(url_for('home'))
    return render_template('dashboard/student.html')

@app.route("/student/profile", methods=['GET', 'POST'])
@login_required
def student_profile():
    if current_user.role != 'student':
        return redirect(url_for('home'))
        
    student = Student.query.filter_by(user_id=current_user.id).first()
    
    if request.method == 'POST':
        if not student:
            student = Student(user_id=current_user.id)
            db.session.add(student)
            
        student.name = request.form.get('name')
        student.gender = request.form.get('gender')
        student.school_name = request.form.get('school_name')
        student.standard = request.form.get('standard')
        student.section = request.form.get('section')
        student.roll_number = request.form.get('roll_number')
        
        db.session.commit()
        flash('Profile updated!', 'success')
        return redirect(url_for('student_dashboard'))
        
    return render_template('student/profile.html', student=student)

@app.route("/student/marks", methods=['GET', 'POST'])
@login_required
def student_marks():
    if current_user.role != 'student':
        return redirect(url_for('home'))
        
    student = Student.query.filter_by(user_id=current_user.id).first()
    if not student:
        flash('Please complete your profile first.', 'warning')
        return redirect(url_for('student_profile'))
        
    if request.method == 'POST':
        # Clear existing marks for simplicity in this demo
        Marks.query.filter_by(student_id=student.id).delete()
        
        # Save new marks
        for subject, score in request.form.items():
            if score:
                mark = Marks(student_id=student.id, subject=subject, marks_obtained=float(score))
                db.session.add(mark)
        
        db.session.commit()
        flash('Marks saved!', 'success')
        return redirect(url_for('student_suggestions'))

    return render_template('student/marks.html', standard=student.standard)

@app.route("/student/suggestions")
@login_required
def student_suggestions():
    if current_user.role != 'student':
        return redirect(url_for('home'))
        
    student = Student.query.filter_by(user_id=current_user.id).first()
    if not student:
        return redirect(url_for('student_profile'))
        
    marks = Marks.query.filter_by(student_id=student.id).all()
    if not marks:
        flash('Please enter marks first.', 'warning')
        return redirect(url_for('student_marks'))
        
    # AI Logic for Suggestions
    try:
        import requests
        import json
        
        marks_summary = ", ".join([f"{m.subject}: {m.marks_obtained}" for m in marks])
        prompt = f"""
        Act as a professional Senior Academic and Career Counselor. The student needs a well-structured and concise career analysis report. 
        
        Student Profile:
        - Standard: {student.standard}
        - School: {student.school_name}
        - Marks: {marks_summary}
        
        Generate a clear and concise report in JSON format with the following structure:
        {{
            "title": "The exact recommended Group or Degree",
            "summary": "Provide a balanced, professional analysis (approx 100-150 words). Focus on the core relationship between their marks and this career path. Include a brief motivational closing.",
            "career_scope": "A concise paragraph explaining the demand and opportunities in this field.",
            "roadmap": ["Step 1: Immediate focus", "Step 2: Degrees/Courses", "Step 3: Key skills", "Step 4: Professional entry"],
            "strong_points": ["Key strength 1", "Key strength 2"],
            "improvement_plan": ["Actionable academic advice", "Skill development tip"]
        }}
        
        CRITICAL: Keep the 'summary' professional and concise (not too long, but not too short).
        Output MUST be raw JSON only, no markdown blocks.
        """
        
        headers = {
            "Authorization": f"Bearer {app.config['OPENROUTER_API_KEY']}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "openrouter/auto", 
            "messages": [{"role": "user", "content": prompt}]
        }
        
        print("Sending request to OpenRouter...")
        response = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=data)
        print(f"Response Status: {response.status_code}")
        print(f"Response Text: {response.text}")
        
        if response.status_code == 200:
            ai_content = response.json()['choices'][0]['message']['content']
            # Clean potential markdown code blocks
            ai_content = ai_content.replace('```json', '').replace('```', '').strip()
            
            try:
                ai_data = json.loads(ai_content)
                suggestion = {
                    'title': ai_data.get('title', 'AI Recommendation'), 
                    'summary': ai_data.get('summary', 'Based on your performance.'),
                    'career_scope': ai_data.get('career_scope', 'Data unavailable.'),
                    'roadmap': ai_data.get('roadmap', []),
                }
                strong_subjects = ai_data.get('strong_points', [])
                weak_subjects = ai_data.get('improvement_plan', []) # Mapping improvement plan to weak_subjects variable for now
            except json.JSONDecodeError:
                # Fallback if AI doesn't return valid JSON
                print("AI returned invalid JSON, utilizing raw text.")
                suggestion = {
                    'title': 'AI Analysis (Raw)', 
                    'summary': ai_content,
                    'career_scope': '',
                    'roadmap': []
                }
                strong_subjects = []
                weak_subjects = []
                
        else:
            print(f"AI API Error: {response.status_code} - {response.text}")
            raise Exception(f"API Failed: {response.status_code}")
            
    except Exception as e:
        print(f"Fallback to local logic due to error: {e}")
        # Fallback Logic
        strong_subjects = []
        weak_subjects = []
        
        maths = 0
        science = 0
        
        for m in marks:
            if m.marks_obtained >= 80:
                strong_subjects.append(m.subject)
            elif m.marks_obtained < 50:
                weak_subjects.append(m.subject)
                
            if m.subject.lower() == 'maths':
                maths = m.marks_obtained
            if m.subject.lower() == 'science':
                science = m.marks_obtained
                
        if student.standard == '10th':
            if maths > 80 and science > 80:
                suggestion = {
                    'title': 'Science Group (PCM/PCB)', 
                    'summary': 'Your generated report based on strong performance in Maths and Science.',
                    'career_scope': 'Engineering, Medicine, Research, and Pure Sciences. High demand fields.',
                    'roadmap': ['Opt for Science Stream', 'Prepare for competitive exams (JEE/NEET)', 'Choose Engineering or Medical degree'],
                    'roadmap': ['Focus on 11th Science', 'Prepare for Entrance Exams', 'Apply for Top Colleges']
                }
            elif maths > 80:
                 suggestion = {
                    'title': 'Commerce with Maths / Computer Science', 
                    'summary': 'Strong mathematical aptitude suitable for analytical roles.',
                    'career_scope': 'Banking, Finance, CA, CS, or Data Analytics.',
                    'roadmap': ['Choose Commerce stream', 'Focus on Accountancy and Maths', ' pursuing B.Com or BBA']
                 }
            else:
                 suggestion = {
                    'title': 'Arts / Commerce / Vocational', 
                    'summary': 'Consider exploring creative or management fields.',
                    'career_scope': 'Journalism, Law, Design, Management, or Civil Services.',
                    'roadmap': ['Choose Arts or Commerce', 'Develop soft skills', 'Explore internships']
                 }
        elif student.standard == '12th':
            strong_subs_lower = [s.lower() for s in strong_subjects]
            
            if 'commerce' in strong_subs_lower or 'accountancy' in strong_subs_lower or 'economics' in strong_subs_lower:
                 suggestion = {
                    'title': 'B.Com / B.B.A / CA / CS', 
                    'summary': 'Excellent profile for Commerce, Business, and Finance sectors.',
                    'career_scope': 'Banking, Chartered Accountancy (CA), Company Secretary (CS), Finance Analyst, Investment Banking, or Business Management.',
                    'roadmap': ['Enroll in B.Com or BBA', 'Prepare for CA/CS foundation (optional)', 'Pursue MBA or Professional Certification']
                 }
            elif 'maths' in strong_subs_lower:
                 suggestion = {
                    'title': 'B.Tech / B.E (Engineering)', 
                    'summary': 'Good fit for technical and engineering roles.',
                    'career_scope': 'Software, Civil, Mechanical, or Electrical engineering careers.',
                    'roadmap': ['Clear Entrance Exams', 'Enroll in B.Tech', 'Build Projects']
                 }
            else:
                 suggestion = {
                    'title': 'B.Sc / B.A / Vocational', 
                    'summary': 'Based on your overall performance, consider Arts or Pure Sciences.',
                    'career_scope': 'Teaching, Research, Civil Services, Journalism, or Creative Arts.',
                    'roadmap': ['Enroll in Undergraduate Degree', 'Specialize in strong subjects', 'Pursue Masters']
                 }

        # Ensure keys match template expectations
        if 'summary' not in suggestion:
             suggestion['summary'] = suggestion.get('reason', 'Based on marks.')
        if 'career_scope' not in suggestion:
             suggestion['career_scope'] = 'Standard career path for this stream.'
        if 'roadmap' not in suggestion:
             suggestion['roadmap'] = ['Step 1', 'Step 2', 'Step 3']
             
        # Map local logic variables to template variables
        # strong_subjects is already a list of strings
        # weak_subjects is already a list of strings
        # Template uses 'strong_subjects' and 'weak_subjects' passed from render_template
        # But we need to make sure the suggestion dict is clean


    return render_template('student/suggestions.html', suggestion=suggestion, strong_subjects=strong_subjects, weak_subjects=weak_subjects)
    
# Teacher Routes

@app.route("/teacher/analytics")
@login_required
def teacher_analytics():
    if current_user.role != 'teacher':
        return redirect(url_for('home'))
        
    # Example Analytics: Count students per standard
    students = Student.query.all()
    std_10_count = Student.query.filter_by(standard='10th').count()
    std_12_count = Student.query.filter_by(standard='12th').count()
    
    return render_template('dashboard/teacher_analytics.html', 
                         students=students, 
                         std_10_count=std_10_count, 
                         std_12_count=std_12_count)

# Admin Routes

@app.route("/admin/users")
@login_required
def admin_users():
    if current_user.role != 'admin':
        return redirect(url_for('home'))
        
    users = User.query.all()
    return render_template('dashboard/admin_users.html', users=users)

# Setup Database Command
@app.cli.command("init-db")
def init_db():
    db.create_all()
    print("Database created!")
    
    # Create Admin if not exists
    if not User.query.filter_by(username='admin').first():
        hashed_password = generate_password_hash('admin123', method='pbkdf2:sha256')
        admin = User(username='admin', email='admin@example.com', password=hashed_password, role='admin')
        db.session.add(admin)
        db.session.commit()
        print("Admin user created (admin/admin123)")

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8080)
