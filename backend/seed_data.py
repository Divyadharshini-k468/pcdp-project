from app import app, db
from models import User, Student, Teacher
from werkzeug.security import generate_password_hash

def seed_users():
    with app.app_context():
        db.create_all()
        
        # 1. Create Admin
        if not User.query.filter_by(username='admin').first():
            hashed_pw = generate_password_hash('admin123', method='pbkdf2:sha256')
            admin = User(username='admin', email='admin@example.com', password=hashed_pw, role='admin')
            db.session.add(admin)
            print("Created Admin: admin / admin123")
        else:
            print("Admin already exists")

        # 2. Create Student
        if not User.query.filter_by(username='student1').first():
            hashed_pw = generate_password_hash('pass', method='pbkdf2:sha256')
            student_user = User(username='student1', email='student1@example.com', password=hashed_pw, role='student')
            db.session.add(student_user)
            db.session.commit() # Commit to get ID
            
            student_profile = Student(user_id=student_user.id, name='Divya', standard='12th', section='A', roll_number='101', gender='Female', school_name='BIT')
            db.session.add(student_profile)
            print("Created Student: student1 / pass")
        else:
            print("Student already exists")

        # 3. Create Teacher
        if not User.query.filter_by(username='teacher1').first():
            hashed_pw = generate_password_hash('pass', method='pbkdf2:sha256')
            teacher_user = User(username='teacher1', email='teacher1@example.com', password=hashed_pw, role='teacher')
            db.session.add(teacher_user)
            db.session.commit()
            
            teacher_profile = Teacher(user_id=teacher_user.id, name='Mrs. Smith')
            db.session.add(teacher_profile)
            print("Created Teacher: teacher1 / pass")
        else:
            print("Teacher already exists")

        db.session.commit()
        print("Database seeded successfully!")

if __name__ == "__main__":
    seed_users()
