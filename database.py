# ══════════════════════════════════════════════════════════════
# Database — SQLite setup + sample college data
# ══════════════════════════════════════════════════════════════

import sqlite3
import os
import random
from datetime import date, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), "college.db")


def get_connection():
    """Get a SQLite connection with row_factory for dict-like access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_database():
    """Create all tables and seed with sample data."""
    conn = get_connection()
    cursor = conn.cursor()

    # ── Create Tables ─────────────────────────────────────────

    cursor.executescript("""
    CREATE TABLE IF NOT EXISTS departments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        hod_name TEXT,
        total_seats INTEGER DEFAULT 60,
        established_year INTEGER
    );

    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        roll_number TEXT NOT NULL UNIQUE,
        email TEXT,
        phone TEXT,
        department_id INTEGER NOT NULL,
        semester INTEGER DEFAULT 1,
        year_of_admission INTEGER,
        gender TEXT CHECK(gender IN ('Male', 'Female', 'Other')),
        date_of_birth TEXT,
        address TEXT,
        city TEXT,
        state TEXT,
        guardian_name TEXT,
        guardian_phone TEXT,
        blood_group TEXT,
        status TEXT DEFAULT 'Active' CHECK(status IN ('Active', 'Inactive', 'Graduated', 'Dropped')),
        cgpa REAL DEFAULT 0.0,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY (department_id) REFERENCES departments(id)
    );

    CREATE TABLE IF NOT EXISTS subjects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        code TEXT NOT NULL UNIQUE,
        department_id INTEGER NOT NULL,
        semester INTEGER NOT NULL,
        credits INTEGER DEFAULT 3,
        subject_type TEXT DEFAULT 'Theory' CHECK(subject_type IN ('Theory', 'Practical', 'Elective')),
        FOREIGN KEY (department_id) REFERENCES departments(id)
    );

    CREATE TABLE IF NOT EXISTS marks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        subject_id INTEGER NOT NULL,
        internal_marks REAL DEFAULT 0,
        external_marks REAL DEFAULT 0,
        total_marks REAL DEFAULT 0,
        max_marks REAL DEFAULT 100,
        grade TEXT,
        exam_type TEXT DEFAULT 'Regular' CHECK(exam_type IN ('Regular', 'Supplementary', 'Improvement')),
        semester INTEGER,
        academic_year TEXT,
        FOREIGN KEY (student_id) REFERENCES students(id),
        FOREIGN KEY (subject_id) REFERENCES subjects(id)
    );

    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        subject_id INTEGER NOT NULL,
        total_classes INTEGER DEFAULT 0,
        classes_attended INTEGER DEFAULT 0,
        percentage REAL DEFAULT 0.0,
        month TEXT,
        year INTEGER,
        FOREIGN KEY (student_id) REFERENCES students(id),
        FOREIGN KEY (subject_id) REFERENCES subjects(id)
    );

    CREATE TABLE IF NOT EXISTS fees (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        semester INTEGER,
        total_fee REAL DEFAULT 0,
        paid_amount REAL DEFAULT 0,
        pending_amount REAL DEFAULT 0,
        payment_date TEXT,
        due_date TEXT,
        status TEXT DEFAULT 'Pending' CHECK(status IN ('Paid', 'Pending', 'Partial', 'Overdue')),
        payment_mode TEXT,
        FOREIGN KEY (student_id) REFERENCES students(id)
    );

    CREATE TABLE IF NOT EXISTS library (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        book_name TEXT NOT NULL,
        book_code TEXT,
        issue_date TEXT,
        due_date TEXT,
        return_date TEXT,
        fine REAL DEFAULT 0,
        status TEXT DEFAULT 'Issued' CHECK(status IN ('Issued', 'Returned', 'Overdue', 'Lost')),
        FOREIGN KEY (student_id) REFERENCES students(id)
    );
    """)

    # ── Check if data already exists ──────────────────────────
    cursor.execute("SELECT COUNT(*) FROM departments")
    if cursor.fetchone()[0] > 0:
        conn.close()
        return  # Already seeded

    # ── Seed Data ─────────────────────────────────────────────
    _seed_data(cursor)
    conn.commit()
    conn.close()


def _seed_data(cursor):
    """Insert realistic sample college data."""

    # ── Departments ───────────────────────────────────────────
    departments = [
        ("Computer Science & Engineering", "Dr. Rajesh Kumar", 120, 2005),
        ("Electronics & Communication", "Dr. Priya Sharma", 60, 2006),
        ("Mechanical Engineering", "Dr. Anil Verma", 60, 2005),
        ("Civil Engineering", "Dr. Sunita Patil", 60, 2007),
        ("Information Technology", "Dr. Vikram Singh", 60, 2010),
        ("Electrical Engineering", "Dr. Meena Deshmukh", 60, 2006),
    ]
    cursor.executemany(
        "INSERT INTO departments (name, hod_name, total_seats, established_year) VALUES (?, ?, ?, ?)",
        departments,
    )

    # ── Students ──────────────────────────────────────────────
    first_names_male = [
        "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan",
        "Krishna", "Ishaan", "Shaurya", "Atharva", "Advait", "Dhruv", "Kabir",
        "Ritvik", "Aarush", "Kian", "Darsh", "Veer", "Yash", "Rohan", "Arnav",
        "Sahil", "Manav", "Tanish", "Pranav", "Nikhil", "Harsh", "Kartik",
        "Rahul", "Amit", "Suresh", "Rakesh", "Vikram", "Deepak", "Mohit",
        "Gaurav", "Varun", "Ankit", "Saurabh", "Piyush", "Akash", "Rishabh",
        "Kunal", "Mayank", "Tushar", "Aakash", "Shreyas", "Parth",
    ]
    first_names_female = [
        "Aanya", "Diya", "Saanvi", "Ananya", "Aadhya", "Aarohi", "Myra",
        "Kavya", "Ishita", "Prisha", "Anika", "Navya", "Meera", "Riya",
        "Sara", "Tara", "Neha", "Pooja", "Sneha", "Divya", "Priya",
        "Shruti", "Aditi", "Swati", "Pallavi", "Komal", "Simran", "Anjali",
        "Nisha", "Tanvi", "Khushi", "Ritika", "Sakshi", "Nikita", "Megha",
    ]
    last_names = [
        "Sharma", "Verma", "Patel", "Singh", "Kumar", "Gupta", "Joshi",
        "Mishra", "Pandey", "Dubey", "Tiwari", "Yadav", "Chauhan", "Rajput",
        "Thakur", "Reddy", "Nair", "Iyer", "Desai", "Shah", "Mehta", "Jain",
        "Agarwal", "Bansal", "Kapoor", "Malhotra", "Bhatia", "Chopra",
        "Saxena", "Srivastava", "Trivedi", "Bhatt", "Kulkarni", "Patil",
        "Deshpande", "Pillai", "Menon", "Das", "Bose", "Chatterjee",
    ]
    cities = [
        "Mumbai", "Delhi", "Bangalore", "Hyderabad", "Pune", "Chennai",
        "Kolkata", "Ahmedabad", "Jaipur", "Lucknow", "Indore", "Bhopal",
        "Nagpur", "Nashik", "Surat", "Chandigarh", "Noida", "Gurgaon",
    ]
    states = [
        "Maharashtra", "Delhi", "Karnataka", "Telangana", "Maharashtra",
        "Tamil Nadu", "West Bengal", "Gujarat", "Rajasthan", "Uttar Pradesh",
        "Madhya Pradesh", "Madhya Pradesh", "Maharashtra", "Maharashtra",
        "Gujarat", "Punjab", "Uttar Pradesh", "Haryana",
    ]
    blood_groups = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]

    students_data = []
    roll_counter = {1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1}

    for i in range(150):
        dept_id = random.randint(1, 6)
        semester = random.randint(1, 8)
        gender = random.choice(["Male", "Male", "Male", "Female", "Female"])  # 60-40 ratio

        if gender == "Male":
            first = random.choice(first_names_male)
        else:
            first = random.choice(first_names_female)
        last = random.choice(last_names)
        name = f"{first} {last}"

        dept_codes = {1: "CSE", 2: "ECE", 3: "ME", 4: "CE", 5: "IT", 6: "EE"}
        roll_num = f"{dept_codes[dept_id]}{2020 + (semester - 1) // 2}{roll_counter[dept_id]:03d}"
        roll_counter[dept_id] += 1

        year_of_admission = 2024 - (semester - 1) // 2
        dob_year = year_of_admission - random.randint(17, 20)
        dob = date(dob_year, random.randint(1, 12), random.randint(1, 28)).isoformat()

        city_idx = random.randint(0, len(cities) - 1)
        email = f"{first.lower()}.{last.lower()}{random.randint(1, 99)}@college.edu"
        phone = f"+91-{random.randint(70000, 99999)}{random.randint(10000, 99999)}"

        guardian_first = random.choice(first_names_male)
        guardian_last = last

        cgpa = round(random.uniform(4.0, 10.0), 2)
        status = random.choices(
            ["Active", "Active", "Active", "Active", "Inactive", "Graduated", "Dropped"],
            weights=[40, 30, 20, 10, 3, 5, 2],
        )[0]

        students_data.append((
            name, roll_num, email, phone, dept_id, semester, year_of_admission,
            gender, dob, f"{random.randint(1, 500)} Main Street",
            cities[city_idx], states[city_idx], f"{guardian_first} {guardian_last}",
            f"+91-{random.randint(70000, 99999)}{random.randint(10000, 99999)}",
            random.choice(blood_groups), status, cgpa,
        ))

    cursor.executemany("""
        INSERT INTO students (name, roll_number, email, phone, department_id, semester,
            year_of_admission, gender, date_of_birth, address, city, state,
            guardian_name, guardian_phone, blood_group, status, cgpa)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, students_data)

    # ── Subjects ──────────────────────────────────────────────
    subjects_data = [
        # CSE subjects
        ("Mathematics I", "CSE101", 1, 1, 4, "Theory"),
        ("Physics", "CSE102", 1, 1, 3, "Theory"),
        ("Programming in C", "CSE103", 1, 1, 4, "Theory"),
        ("C Programming Lab", "CSE104", 1, 1, 2, "Practical"),
        ("Data Structures", "CSE201", 1, 2, 4, "Theory"),
        ("Digital Logic", "CSE202", 1, 2, 3, "Theory"),
        ("OOP with Java", "CSE203", 1, 2, 4, "Theory"),
        ("Data Structures Lab", "CSE204", 1, 2, 2, "Practical"),
        ("Database Systems", "CSE301", 1, 3, 4, "Theory"),
        ("Operating Systems", "CSE302", 1, 3, 4, "Theory"),
        ("Computer Networks", "CSE303", 1, 3, 3, "Theory"),
        ("DBMS Lab", "CSE304", 1, 3, 2, "Practical"),
        ("Software Engineering", "CSE401", 1, 4, 3, "Theory"),
        ("Machine Learning", "CSE402", 1, 4, 4, "Elective"),
        ("Web Development", "CSE403", 1, 4, 3, "Theory"),
        ("Artificial Intelligence", "CSE501", 1, 5, 4, "Elective"),
        ("Cloud Computing", "CSE502", 1, 5, 3, "Elective"),
        # ECE subjects
        ("Circuit Theory", "ECE101", 2, 1, 4, "Theory"),
        ("Electronics Devices", "ECE201", 2, 2, 4, "Theory"),
        ("Signals & Systems", "ECE301", 2, 3, 4, "Theory"),
        ("VLSI Design", "ECE401", 2, 4, 3, "Elective"),
        # ME subjects
        ("Engineering Mechanics", "ME101", 3, 1, 4, "Theory"),
        ("Thermodynamics", "ME201", 3, 2, 4, "Theory"),
        ("Fluid Mechanics", "ME301", 3, 3, 4, "Theory"),
        ("Manufacturing Processes", "ME401", 3, 4, 3, "Theory"),
        # CE subjects
        ("Surveying", "CE101", 4, 1, 4, "Theory"),
        ("Structural Analysis", "CE201", 4, 2, 4, "Theory"),
        ("Geotechnical Engineering", "CE301", 4, 3, 4, "Theory"),
        # IT subjects
        ("Web Technologies", "IT101", 5, 1, 3, "Theory"),
        ("Cyber Security", "IT201", 5, 2, 3, "Theory"),
        ("Data Science", "IT301", 5, 3, 4, "Elective"),
        # EE subjects
        ("Electrical Machines", "EE101", 6, 1, 4, "Theory"),
        ("Power Systems", "EE201", 6, 2, 4, "Theory"),
        ("Control Systems", "EE301", 6, 3, 4, "Theory"),
    ]
    cursor.executemany("""
        INSERT INTO subjects (name, code, department_id, semester, credits, subject_type)
        VALUES (?, ?, ?, ?, ?, ?)
    """, subjects_data)

    # ── Marks ─────────────────────────────────────────────────
    cursor.execute("SELECT id, department_id, semester FROM students")
    students = cursor.fetchall()
    cursor.execute("SELECT id, department_id, semester FROM subjects")
    subjects = cursor.fetchall()

    marks_data = []
    for student in students:
        sid, dept_id, student_sem = student
        # Get subjects for this student's department and semesters up to current
        relevant_subjects = [
            s for s in subjects
            if s[1] == dept_id and s[2] <= student_sem
        ]
        for subj in relevant_subjects:
            subj_id = subj[0]
            internal = round(random.uniform(10, 40), 1)  # out of 40
            external = round(random.uniform(15, 60), 1)  # out of 60
            total = round(internal + external, 1)

            if total >= 90:
                grade = "O"
            elif total >= 80:
                grade = "A+"
            elif total >= 70:
                grade = "A"
            elif total >= 60:
                grade = "B+"
            elif total >= 50:
                grade = "B"
            elif total >= 40:
                grade = "C"
            else:
                grade = "F"

            marks_data.append((
                sid, subj_id, internal, external, total, 100, grade,
                "Regular", subj[2], "2024-25",
            ))

    cursor.executemany("""
        INSERT INTO marks (student_id, subject_id, internal_marks, external_marks,
            total_marks, max_marks, grade, exam_type, semester, academic_year)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, marks_data)

    # ── Attendance ────────────────────────────────────────────
    months = ["January", "February", "March", "April", "May",
              "August", "September", "October", "November", "December"]
    attendance_data = []
    for student in students:
        sid, dept_id, student_sem = student
        relevant_subjects = [
            s for s in subjects
            if s[1] == dept_id and s[2] == student_sem
        ]
        for subj in relevant_subjects:
            for month in random.sample(months, min(6, len(months))):
                total_classes = random.randint(20, 30)
                attended = random.randint(int(total_classes * 0.5), total_classes)
                pct = round((attended / total_classes) * 100, 1)
                attendance_data.append((
                    sid, subj[0], total_classes, attended, pct, month, 2025,
                ))

    cursor.executemany("""
        INSERT INTO attendance (student_id, subject_id, total_classes,
            classes_attended, percentage, month, year)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, attendance_data)

    # ── Fees ──────────────────────────────────────────────────
    fees_data = []
    for student in students:
        sid = student[0]
        student_sem = student[2]
        for sem in range(1, student_sem + 1):
            total_fee = random.choice([45000, 50000, 55000, 60000, 65000, 75000])
            status_choice = random.choices(
                ["Paid", "Partial", "Pending", "Overdue"],
                weights=[60, 15, 15, 10],
            )[0]

            if status_choice == "Paid":
                paid = total_fee
                pending = 0
            elif status_choice == "Partial":
                paid = random.randint(int(total_fee * 0.3), int(total_fee * 0.8))
                pending = total_fee - paid
            else:
                paid = 0
                pending = total_fee

            pay_date = date(2024, random.randint(1, 12), random.randint(1, 28)).isoformat()
            due_date = date(2025, random.randint(1, 6), 15).isoformat()
            mode = random.choice(["Online", "Cash", "Cheque", "UPI", "Card"])

            fees_data.append((
                sid, sem, total_fee, paid, pending, pay_date, due_date,
                status_choice, mode,
            ))

    cursor.executemany("""
        INSERT INTO fees (student_id, semester, total_fee, paid_amount, pending_amount,
            payment_date, due_date, status, payment_mode)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, fees_data)

    # ── Library ───────────────────────────────────────────────
    books = [
        ("Introduction to Algorithms", "LIB001"),
        ("Data Structures using C", "LIB002"),
        ("Operating System Concepts", "LIB003"),
        ("Computer Networks", "LIB004"),
        ("Database Management Systems", "LIB005"),
        ("Machine Learning", "LIB006"),
        ("Artificial Intelligence: A Modern Approach", "LIB007"),
        ("Software Engineering", "LIB008"),
        ("Digital Logic Design", "LIB009"),
        ("Engineering Mathematics", "LIB010"),
        ("Python Programming", "LIB011"),
        ("Java: The Complete Reference", "LIB012"),
        ("Web Development with HTML & CSS", "LIB013"),
        ("Cloud Computing Concepts", "LIB014"),
        ("Discrete Mathematics", "LIB015"),
        ("Theory of Computation", "LIB016"),
        ("Compiler Design", "LIB017"),
        ("Microprocessors & Microcontrollers", "LIB018"),
        ("Control Systems Engineering", "LIB019"),
        ("Strength of Materials", "LIB020"),
    ]
    library_data = []
    for _ in range(200):
        sid = random.randint(1, 150)
        book = random.choice(books)
        issue = date(2025, random.randint(1, 3), random.randint(1, 28))
        due = issue + timedelta(days=14)
        status = random.choices(["Issued", "Returned", "Overdue", "Lost"], weights=[30, 50, 15, 5])[0]
        return_dt = None
        fine = 0
        if status == "Returned":
            return_dt = (issue + timedelta(days=random.randint(5, 20))).isoformat()
            if date.fromisoformat(return_dt) > due:
                fine = (date.fromisoformat(return_dt) - due).days * 5
        elif status == "Overdue":
            fine = random.randint(10, 100)

        library_data.append((
            sid, book[0], book[1], issue.isoformat(), due.isoformat(),
            return_dt, fine, status,
        ))

    cursor.executemany("""
        INSERT INTO library (student_id, book_name, book_code, issue_date, due_date,
            return_date, fine, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, library_data)


def get_schema_info():
    """Return schema description for AI prompt."""
    return {
        "database": "College Management System (SQLite)",
        "tables": {
            "departments": {
                "desc": "College departments (CSE, ECE, ME, CE, IT, EE)",
                "columns": "id, name, hod_name, total_seats, established_year",
            },
            "students": {
                "desc": "Student records with personal info, academic details",
                "columns": "id, name, roll_number, email, phone, department_id (FK→departments), semester (1-8), year_of_admission, gender (Male/Female/Other), date_of_birth, address, city, state, guardian_name, guardian_phone, blood_group, status (Active/Inactive/Graduated/Dropped), cgpa (0-10), created_at",
            },
            "subjects": {
                "desc": "Subjects/courses offered per department per semester",
                "columns": "id, name, code, department_id (FK→departments), semester, credits, subject_type (Theory/Practical/Elective)",
            },
            "marks": {
                "desc": "Student exam marks — internal (out of 40) + external (out of 60) = total (out of 100)",
                "columns": "id, student_id (FK→students), subject_id (FK→subjects), internal_marks, external_marks, total_marks, max_marks (100), grade (O/A+/A/B+/B/C/F), exam_type (Regular/Supplementary/Improvement), semester, academic_year",
            },
            "attendance": {
                "desc": "Monthly attendance per student per subject",
                "columns": "id, student_id (FK→students), subject_id (FK→subjects), total_classes, classes_attended, percentage, month, year",
            },
            "fees": {
                "desc": "Fee payment records per student per semester",
                "columns": "id, student_id (FK→students), semester, total_fee, paid_amount, pending_amount, payment_date, due_date, status (Paid/Pending/Partial/Overdue), payment_mode (Online/Cash/Cheque/UPI/Card)",
            },
            "library": {
                "desc": "Library book issue/return tracking",
                "columns": "id, student_id (FK→students), book_name, book_code, issue_date, due_date, return_date, fine, status (Issued/Returned/Overdue/Lost)",
            },
        },
    }


def execute_query(sql, params=None):
    """Execute a SELECT query and return results as list of dicts."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        if params:
            cursor.execute(sql, params)
        else:
            cursor.execute(sql)
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        rows = cursor.fetchall()
        return {
            "success": True,
            "columns": columns,
            "rows": [list(row) for row in rows],
            "row_count": len(rows),
        }
    except Exception as e:
        return {"success": False, "error": str(e), "columns": [], "rows": [], "row_count": 0}
    finally:
        conn.close()


def get_table_names():
    """Return list of all table names."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [row[0] for row in cursor.fetchall()]
    conn.close()
    return tables
