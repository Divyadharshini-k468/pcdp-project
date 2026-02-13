from app import app, db
from models import User

def check_users():
    with app.app_context():
        print(f"Database URI: {app.config['SQLALCHEMY_DATABASE_URI']}")
        users = User.query.all()
        print(f"Total Users Found: {len(users)}")
        for u in users:
            print(f"User: {u.username} | Role: {u.role} | Password Hash: {u.password[:10]}...")

if __name__ == "__main__":
    check_users()
