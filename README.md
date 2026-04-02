# 🏥 Appointify — Doctor Appointment Booking System
### DBMS Mini Project | Flask + SQLite | Full Stack

---

## 📋 PROBLEM STATEMENT

Appointify is a web-based Doctor Appointment Booking System that allows patients to register, login, view doctors, book appointments, reschedule, and cancel bookings. It demonstrates a complete two-tier architecture with frontend (HTML/CSS/JS), backend (Python Flask), and database (SQLite) layers.

---

## 🗂️ PROJECT STRUCTURE

```
appointify/
├── app.py               ← Flask backend (all APIs)
├── requirements.txt     ← Python dependencies
├── appointify.db        ← SQLite database (auto-created on first run)
└── templates/
    ├── index.html       ← Landing + Auth page
    └── dashboard.html   ← Patient Dashboard (CRUD operations)
```

---

## 🧩 ER DIAGRAM (Text Format)

```
┌──────────────────┐        ┌────────────────────┐       ┌──────────────────────┐
│      USERS       │        │    APPOINTMENTS     │       │      DOCTORS         │
├──────────────────┤        ├────────────────────┤       ├──────────────────────┤
│ user_id (PK)     │ 1    M │ appointment_id (PK) │ M   1 │ doctor_id (PK)       │
│ name             ├────────┤ user_id (FK)        ├───────┤ name                 │
│ email (UNIQUE)   │        │ doctor_id (FK)      │       │ specialization       │
│ phone            │        │ date                │       │ available_from       │
│ password         │        │ time_slot           │       │ available_to         │
│ created_at       │        │ status              │       │ fee                  │
└──────────────────┘        │ notes               │       └──────────────────────┘
                            │ created_at          │
                            └────────────────────┘

Relationships:
  • User → Appointments  : One-to-Many (1:M)
  • Doctor → Appointments: One-to-Many (1:M)
  • UNIQUE constraint on (doctor_id, date, time_slot) prevents double booking
```

---

## 🧮 NORMALIZATION (UNF → 3NF)

### UNF (Unnormalized Form)
```
Appointment(PatientName, Email, Phone, DoctorName, Specialization, AvailableFrom, AvailableTo, Fee, Date, TimeSlot, Status, Notes)
```
Problems: Repeating data, multi-valued attributes, no atomic separation.

---

### 1NF (First Normal Form)
**Rule**: All attributes must be atomic, no repeating groups.
```
Appointment(PatientName, Email, Phone, DoctorName, Specialization, AvailableFrom, AvailableTo, Fee, Date, TimeSlot, Status)
```
✅ All values are atomic. Primary Key: (Email, DoctorName, Date, TimeSlot)

---

### 2NF (Second Normal Form)
**Rule**: Remove partial dependencies — all non-key attributes depend on the WHOLE primary key.

Since the composite key is (Email, DoctorName, Date, TimeSlot):
- PatientName, Phone depend only on Email → move to USERS
- DoctorName, Specialization, AvailableFrom, AvailableTo, Fee depend only on DoctorName → move to DOCTORS

```
USERS(user_id PK, name, email UNIQUE, phone, password)
DOCTORS(doctor_id PK, name, specialization, available_from, available_to, fee)
APPOINTMENTS(appointment_id PK, user_id FK, doctor_id FK, date, time_slot, status, notes)
```
✅ All non-key attributes fully depend on their primary key.

---

### 3NF (Third Normal Form)
**Rule**: No transitive dependencies (non-key attribute depending on another non-key attribute).

Checking APPOINTMENTS:
- status depends on appointment_id ✅ (no transitive dependency)
- notes depends on appointment_id ✅
- date, time_slot depend on appointment_id ✅

Checking USERS: All attributes depend directly on user_id ✅
Checking DOCTORS: All attributes depend directly on doctor_id ✅

**Result**: All three tables are in 3NF. No redundant or transitive dependencies.

---

## 🗄️ SQL IMPLEMENTATION

### CREATE TABLES
```sql
CREATE TABLE users (
    user_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    email      TEXT NOT NULL UNIQUE,
    phone      TEXT NOT NULL,
    password   TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE doctors (
    doctor_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT NOT NULL,
    specialization TEXT NOT NULL,
    available_from TEXT NOT NULL,
    available_to   TEXT NOT NULL,
    fee            INTEGER DEFAULT 500
);

CREATE TABLE appointments (
    appointment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    doctor_id      INTEGER NOT NULL REFERENCES doctors(doctor_id) ON DELETE CASCADE,
    date           TEXT NOT NULL,
    time_slot      TEXT NOT NULL,
    status         TEXT NOT NULL DEFAULT 'confirmed',
    notes          TEXT,
    created_at     TEXT DEFAULT (datetime('now')),
    UNIQUE(doctor_id, date, time_slot)          -- Prevents double booking
);
```

### INSERT
```sql
INSERT INTO users (name, email, phone, password) VALUES ('Aryan Shah', 'aryan@example.com', '9876543210', '<hashed>');
INSERT INTO appointments (user_id, doctor_id, date, time_slot) VALUES (1, 2, '2025-07-20', '10:00');
```

### SELECT
```sql
-- All appointments for a user with doctor details
SELECT a.appointment_id, a.date, a.time_slot, a.status, d.name, d.specialization
FROM appointments a JOIN doctors d ON a.doctor_id = d.doctor_id
WHERE a.user_id = 1 ORDER BY a.date;
```

### UPDATE
```sql
UPDATE appointments SET date='2025-07-22', time_slot='11:00'
WHERE appointment_id=1 AND user_id=1;
```

### DELETE (Soft Delete / Cancel)
```sql
UPDATE appointments SET status='cancelled' WHERE appointment_id=1 AND user_id=1;
```

---

## 🔌 TWO-TIER ARCHITECTURE

```
┌────────────────────────────────────┐
│        TIER 1: PRESENTATION        │
│   HTML + CSS + JavaScript          │
│   • Forms, UI, Validation          │
│   • fetch() API calls              │
└──────────────┬─────────────────────┘
               │  HTTP / REST API
               ▼
┌────────────────────────────────────┐
│        TIER 2: APPLICATION +DATA   │
│   Python Flask (Backend)           │
│   • Route handlers                 │
│   • Business logic                 │
│   • Session management             │
│   • sqlite3 (ODBC/JDBC analog)     │
│             ↕                      │
│   SQLite Database                  │
│   • appointify.db                  │
└────────────────────────────────────┘
```

**Flask as JDBC/ODBC**: Python's `sqlite3` module acts like a JDBC driver — it provides a standard API to connect, execute queries, and fetch results from the relational database, abstracting low-level DB communication.

---

## ⚙️ CRUD OPERATIONS

| Operation | Endpoint | Description |
|-----------|----------|-------------|
| CREATE | POST /api/register | Register new user |
| CREATE | POST /api/appointments | Book appointment |
| READ | GET /api/appointments | View all appointments |
| READ | GET /api/doctors | View all doctors |
| READ | GET /api/slots | View available time slots |
| UPDATE | PUT /api/appointments/:id | Reschedule appointment |
| DELETE | DELETE /api/appointments/:id | Cancel (soft delete) |

---

## 🧪 VALIDATION (ALL LEVELS)

### Frontend (JavaScript)
- Email format validation using regex
- Required field checks before API calls
- Date cannot be in the past
- Slot must be selected before booking

### Backend (Flask)
- All fields validated server-side
- Email format checked with string operations
- Phone must be numeric, min 10 digits
- Password min 6 characters
- Date validated against today's date
- Duplicate email: caught by UNIQUE constraint → 409 response
- Slot conflict: caught by UNIQUE(doctor_id, date, time_slot) → 409 response

### Database (SQLite Constraints)
- PRIMARY KEY on all entity IDs
- UNIQUE on users.email
- UNIQUE on (doctor_id, date, time_slot) — prevents double booking
- NOT NULL on required columns
- FOREIGN KEY with ON DELETE CASCADE
- PRAGMA foreign_keys = ON (enforced at runtime)

---

## 🚀 DEPLOYMENT

### Run Locally
```bash
# 1. Clone / navigate to project folder
cd appointify

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
python app.py

# 5. Open browser
# http://localhost:5000
```

### Deploy to Render (Free)
```bash
# 1. Push to GitHub

# 2. Add Procfile
echo "web: python app.py" > Procfile

# 3. In app.py change last line to:
# app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))

# 4. Go to https://render.com → New Web Service
# Connect GitHub repo, set Start Command: python app.py
# Deploy!
```

### Deploy to Railway
```bash
# 1. Install Railway CLI
# 2. railway login
# 3. railway init
# 4. railway up
```

---

## 📊 API REFERENCE

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | /api/register | No | Register user |
| POST | /api/login | No | Login |
| POST | /api/logout | Yes | Logout |
| GET | /api/me | No | Check session |
| GET | /api/doctors | No | List all doctors |
| GET | /api/slots?doctor_id=&date= | No | Get available slots |
| POST | /api/appointments | Yes | Book appointment |
| GET | /api/appointments | Yes | Get user's appointments |
| PUT | /api/appointments/:id | Yes | Update/reschedule |
| DELETE | /api/appointments/:id | Yes | Cancel appointment |

---

*Built for DBMS Mini Project | Flask + SQLite + HTML/CSS/JS*
