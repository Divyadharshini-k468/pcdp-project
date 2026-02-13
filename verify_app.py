from app import app, db, User, Student, Marks
from werkzeug.security import generate_password_hash

def verify_system():
    with app.app_context():
        # Create Tables
        db.create_all()
        print("[PASS] Database tables created")
        
        # Check Admin
        admin = User.query.filter_by(username='admin').first()
        if admin:
            print(f"[PASS] Admin user exists: {admin.username}")
        else:
            print("[FAIL] Admin user not found!")
            
        # Create Test Student
        if not User.query.filter_by(username='student1').first():
            hashed_pw = generate_password_hash('pass', method='pbkdf2:sha256')
            student_user = User(username='student1', email='student1@test.com', password=hashed_pw, role='student')
            db.session.add(student_user)
            db.session.commit()
            
            student_profile = Student(user_id=student_user.id, name="Test Student", gender="Male", 
                                    school_name="ABC School", standard="10th", section="A", roll_number="101")
            db.session.add(student_profile)
            db.session.commit()
            print("[PASS] Created test student1")
        else:
            print("[PASS] Test student1 already exists")
            
        # Verify Relationships
        student_user = User.query.filter_by(username='student1').first()
        if student_user.student_profile:
            print(f"[PASS] Student profile linked to user: {student_user.student_profile.name}")
        else:
            print("[FAIL] Student profile not linked!")

if __name__ == "__main__":
    verify_system()
