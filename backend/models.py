from datetime import datetime
from flask_login import UserMixin
from extensions import db, login_manager

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    image_file = db.Column(db.String(20), nullable=False, default='default.jpg')
    password = db.Column(db.String(60), nullable=False)
    role = db.Column(db.String(10), nullable=False) # 'admin', 'teacher', 'student'
    
    # Relationships
    student_profile = db.relationship('Student', backref='user', uselist=False, lazy=True)
    teacher_profile = db.relationship('Teacher', backref='user', uselist=False, lazy=True)

    def __repr__(self):
        return f"User('{self.username}', '{self.email}', '{self.role}')"

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    school_name = db.Column(db.String(100), nullable=False)
    standard = db.Column(db.String(10), nullable=False) # '10th', '11th', '12th'
    section = db.Column(db.String(5), nullable=False)
    roll_number = db.Column(db.String(20), nullable=False)
    
    marks = db.relationship('Marks', backref='student', lazy=True)
    group_choice = db.relationship('GroupChoice', backref='student', uselist=False, lazy=True)

    def __repr__(self):
        return f"Student('{self.name}', '{self.standard}', '{self.section}')"

class Teacher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    # Add other teacher specific fields if needed

    def __repr__(self):
        return f"Teacher('{self.name}')"

class Marks(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    subject = db.Column(db.String(50), nullable=False)
    marks_obtained = db.Column(db.Float, nullable=False)
    max_marks = db.Column(db.Float, default=100.0)

    def __repr__(self):
        return f"Marks('{self.subject}', '{self.marks_obtained}')"

class GroupChoice(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    selected_group = db.Column(db.String(50), nullable=False)
    # Could add rationale or timestamp

    def __repr__(self):
        return f"GroupChoice('{self.selected_group}')"
