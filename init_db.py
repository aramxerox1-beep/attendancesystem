#!/usr/bin/env python
"""
Setup script to initialize the database with demo data.
Run this once to set up the system with sample users.
"""

import os
import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app import app, db
from models import User

def init_db():
    with app.app_context():
        # Ensure database directory exists
        db_path = Path(__file__).parent / 'attendance.db'
        print(f"Creating database at: {db_path}")
        
        # Drop all existing tables and recreate
        db.drop_all()
        db.create_all()
        print("✅ Tables created")
        
        # Create admin user
        admin = User(
            userid='admin',
            name='Administrator',
            email='admin@company.com',
            role='admin',
            is_active=True
        )
        admin.set_password('admin123')
        db.session.add(admin)
        print("✅ Admin user created")
        
        # Create demo employees
        employees_data = [
            ('emp001', 'John Smith', 'john@company.com'),
            ('emp002', 'Sarah Johnson', 'sarah@company.com'),
            ('emp003', 'Michael Brown', 'michael@company.com'),
            ('emp004', 'Emily Davis', 'emily@company.com'),
            ('emp005', 'David Wilson', 'david@company.com'),
        ]
        
        for userid, name, email in employees_data:
            employee = User(
                userid=userid,
                name=name,
                email=email,
                role='employee',
                is_active=True
            )
            employee.set_password('emp123')
            db.session.add(employee)
            print(f"✅ Employee created: {userid}")
        
        db.session.commit()
        print("✅ All changes committed to database")
        
        print("✅ Database initialized successfully!")
        print("\nDemo Credentials:")
        print("-" * 40)
        print("Admin:")
        print("  User ID: admin")
        print("  Password: admin123")
        print("\nEmployees:")
        print("  User ID: emp001 to emp005")
        print("  Password: emp123")
        print("-" * 40)

if __name__ == '__main__':
    init_db()
