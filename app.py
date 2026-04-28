from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_file
from models import db, User, Attendance
from datetime import datetime, timedelta, date
from functools import wraps
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
import io
import os
from pathlib import Path
import calendar

app = Flask(__name__)
# Use absolute path for database
db_path = Path(__file__).parent / 'attendance.db'
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
app.config['SECRET_KEY'] = 'your_secret_key_change_this'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Create database tables
with app.app_context():
    db.create_all()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if user.role != 'admin':
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def get_attendance_calendar(user_id, year=None, month=None):
    """Generate calendar data with attendance information for a specific user."""
    if year is None:
        year = date.today().year
    if month is None:
        month = date.today().month
    
    # Get all attendance records for the user in this month
    month_start = date(year, month, 1)
    if month == 12:
        month_end = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        month_end = date(year, month + 1, 1) - timedelta(days=1)
    
    attendance_records = Attendance.query.filter(
        Attendance.user_id == user_id,
        Attendance.date >= month_start,
        Attendance.date <= month_end
    ).all()
    
    # Create a dictionary for quick lookup
    attendance_dict = {record.date: record for record in attendance_records}
    
    # Generate calendar weeks
    cal = calendar.monthcalendar(year, month)
    calendar_data = []
    
    for week in cal:
        week_data = []
        for day in week:
            if day == 0:
                week_data.append(None)
            else:
                day_date = date(year, month, day)
                record = attendance_dict.get(day_date)
                week_data.append({
                    'day': day,
                    'date': day_date,
                    'status': record.status if record else None,
                    'has_record': record is not None
                })
        calendar_data.append(week_data)
    
    return {
        'year': year,
        'month': month,
        'month_name': calendar.month_name[month],
        'calendar': calendar_data
    }

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        userid = request.form.get('userid')
        password = request.form.get('password')
        user = User.query.filter_by(userid=userid).first()
        
        if user and user.check_password(password) and user.is_active:
            session['user_id'] = user.id
            session['username'] = user.name
            session['role'] = user.role
            
            # Redirect to admin dashboard if admin, otherwise employee dashboard
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Invalid credentials or account inactive')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    user = User.query.get(session['user_id'])
    today = date.today()
    
    # Get today's attendance
    today_attendance = Attendance.query.filter_by(
        user_id=user.id,
        date=today
    ).first()
    
    # Get last 7 days attendance
    week_ago = today - timedelta(days=7)
    recent_attendance = Attendance.query.filter(
        Attendance.user_id == user.id,
        Attendance.date >= week_ago
    ).order_by(Attendance.date.desc()).all()
    
    # Get calendar data
    cal_data = get_attendance_calendar(user.id)
    
    return render_template('dashboard.html', 
                         user=user,
                         today_attendance=today_attendance,
                         recent_attendance=recent_attendance,
                         calendar=cal_data)

@app.route('/clock-in', methods=['POST'])
@login_required
def clock_in():
    user_id = session['user_id']
    today = date.today()
    
    # Check if already clocked in today
    today_attendance = Attendance.query.filter_by(
        user_id=user_id,
        date=today
    ).first()
    
    if today_attendance is None:
        today_attendance = Attendance(
            user_id=user_id,
            date=today,
            status='present'
        )
        db.session.add(today_attendance)
    
    today_attendance.clock_in = datetime.now()
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Clocked in successfully'})

@app.route('/clock-out', methods=['POST'])
@login_required
def clock_out():
    user_id = session['user_id']
    today = date.today()
    
    today_attendance = Attendance.query.filter_by(
        user_id=user_id,
        date=today
    ).first()
    
    if today_attendance:
        today_attendance.clock_out = datetime.now()
        today_attendance.calculate_hours()
        db.session.commit()
        return jsonify({'success': True, 'message': 'Clocked out successfully'})
    
    return jsonify({'success': False, 'message': 'No clock-in found for today'})

@app.route('/attendance-history')
@login_required
def attendance_history():
    user_id = session['user_id']
    user = User.query.get(user_id)
    
    # Get all attendance records for this user
    attendance = Attendance.query.filter_by(user_id=user_id).order_by(Attendance.date.desc()).all()
    
    return render_template('attendance_history.html', user=user, attendance=attendance)

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    total_users = User.query.filter_by(role='employee').count()
    total_attendance = Attendance.query.count()
    
    today = date.today()
    today_present = Attendance.query.filter_by(
        date=today,
        status='present'
    ).count()
    
    # Get all employees
    employees = User.query.filter_by(role='employee').all()
    
    return render_template('admin_dashboard.html',
                         total_users=total_users,
                         total_attendance=total_attendance,
                         today_present=today_present,
                         employees=employees,
                         today=today)

@app.route('/admin/employees-hours')
@admin_required
def employees_hours():
    """Display all employees with their total hours worked"""
    employees = User.query.filter_by(role='employee').all()
    
    # Calculate stats for each employee
    employee_stats = []
    for emp in employees:
        attendance = Attendance.query.filter_by(user_id=emp.id).all()
        total_hours = sum([a.hours_worked or 0 for a in attendance])
        days_present = len([a for a in attendance if a.status == 'present'])
        days_absent = len([a for a in attendance if a.status == 'absent'])
        
        employee_stats.append({
            'user': emp,
            'total_hours': total_hours,
            'days_present': days_present,
            'days_absent': days_absent,
            'total_days': len(attendance)
        })
    
    # Sort by total hours (highest first)
    employee_stats.sort(key=lambda x: x['total_hours'], reverse=True)
    
    return render_template('employees_hours.html', employee_stats=employee_stats)

@app.route('/admin/employees')
@admin_required
def admin_employees():
    employees = User.query.filter_by(role='employee').all()
    return render_template('admin_employees.html', employees=employees)

@app.route('/admin/employee/<int:user_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_employee(user_id):
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        user.name = request.form.get('name')
        user.email = request.form.get('email')
        user.userid = request.form.get('userid')
        
        # Update password if provided
        new_password = request.form.get('password')
        if new_password and new_password.strip():
            user.set_password(new_password)
        
        # Update status
        is_active = request.form.get('is_active')
        user.is_active = is_active == 'on'
        
        db.session.commit()
        return redirect(url_for('admin_employee_detail', user_id=user.id))
    
    return render_template('edit_employee.html', user=user)

@app.route('/admin/employee/<int:user_id>')
@admin_required
def admin_employee_detail(user_id):
    user = User.query.get_or_404(user_id)
    attendance = Attendance.query.filter_by(user_id=user_id).order_by(Attendance.date.desc()).all()
    
    # Calculate stats
    total_hours = sum([a.hours_worked or 0 for a in attendance])
    days_present = len([a for a in attendance if a.status == 'present'])
    
    # Get calendar data
    cal_data = get_attendance_calendar(user_id)
    
    return render_template('admin_employee_detail.html',
                         user=user,
                         attendance=attendance,
                         total_hours=total_hours,
                         days_present=days_present,
                         calendar=cal_data)

@app.route('/admin/add-employee', methods=['GET', 'POST'])
@admin_required
def add_employee():
    if request.method == 'POST':
        userid = request.form.get('userid')
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        
        if User.query.filter_by(userid=userid).first():
            return render_template('add_employee.html', error='User ID already exists')
        
        user = User(userid=userid, name=name, email=email, role='employee')
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        return redirect(url_for('admin_employees'))
    
    return render_template('add_employee.html')

@app.route('/admin/export-report')
@admin_required
def export_report():
    month = request.args.get('month', datetime.now().month, type=int)
    year = request.args.get('year', datetime.now().year, type=int)
    
    # Create workbook
    wb = Workbook()
    ws = wb.active
    ws.title = f"Attendance {month}/{year}"
    
    # Add headers
    headers = ['Employee ID', 'Employee Name', 'Date', 'Clock In', 'Clock Out', 'Hours Worked', 'Status']
    ws.append(headers)
    
    # Style header
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")
    
    # Get data
    employees = User.query.filter_by(role='employee').all()
    
    for emp in employees:
        attendance = Attendance.query.filter_by(user_id=emp.id).filter(
            db.extract('month', Attendance.date) == month,
            db.extract('year', Attendance.date) == year
        ).all()
        
        for att in attendance:
            ws.append([
                emp.userid,
                emp.name,
                att.date.strftime('%Y-%m-%d'),
                att.clock_in.strftime('%H:%M:%S') if att.clock_in else '-',
                att.clock_out.strftime('%H:%M:%S') if att.clock_out else '-',
                f"{att.hours_worked:.2f}" if att.hours_worked else '-',
                att.status
            ])
    
    # Adjust column width
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(cell.value)
            except:
                pass
        ws.column_dimensions[column_letter].width = max_length + 2
    
    # Save to bytes
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'attendance_report_{month}_{year}.xlsx'
    )

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
