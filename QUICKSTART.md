# Quick Start Guide

Get your Attendance System up and running in 5 minutes!

## Step 1: Install Dependencies
Open PowerShell or Command Prompt and run:
```
cd attendance
pip install -r requirements.txt
```

## Step 2: Initialize Database
Create the database with demo users:
```
python init_db.py
```

You should see:
```
✅ Database initialized successfully!

Demo Credentials:
----------------------------------------
Admin:
  User ID: admin
  Password: admin123

Employees:
  User ID: emp001 to emp005
  Password: emp123
----------------------------------------
```

## Step 3: Start the Application
Run:
```
python app.py
```

You should see:
```
* Running on http://127.0.0.1:5000
```

## Step 4: Open in Browser
Go to: **http://localhost:5000**

## Step 5: Try It Out

### Test as Employee
1. Login with: `emp001` / `emp123`
2. Click "🟢 Clock In" button
3. After some time, click "🔴 Clock Out"
4. Check "History" to see your records

### Test as Admin
1. Logout (top right)
2. Login with: `admin` / `admin123`
3. Explore:
   - **Admin Dashboard** - Overview of all employees
   - **Manage Employees** - View/add employees
   - **Export Report** - Download attendance as Excel

## That's It! 🎉

Your attendance system is ready to use!

## Adding Real Employees

To add a new employee:

1. Login as admin
2. Click "Manage Employees" in navbar
3. Click "➕ Add Employee"
4. Fill in:
   - Employee ID (unique username)
   - Full Name
   - Email (optional)
   - Password
5. Click "✅ Add Employee"

The new employee can now login with their User ID and password.

## Need Help?

**If you see "Port already in use":**
- Close other applications using port 5000
- Or run on a different port: `python app.py` (modify app.py line to change port)

**If database errors occur:**
- Delete `attendance.db` file
- Run `python init_db.py` again

**For issues:**
- Check README.md for more details
- Verify all files are in the `attendance` folder
- Make sure Python and pip are installed

## Mobile Access

Since the app works on mobile browsers, you can access it from:
- Desktop: `http://localhost:5000`
- Phone/Tablet: `http://YOUR-COMPUTER-IP:5000`
  - Find your IP: Run `ipconfig` and look for IPv4 Address

---

**Happy tracking!** ⏱️
