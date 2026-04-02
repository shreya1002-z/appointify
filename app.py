from flask import Flask, request, jsonify, render_template, session
import sqlite3
import hashlib
import os
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = os.urandom(24)
DB_PATH = "appointify.db"

# ──────────────────────────────────────────────
#  DATABASE SETUP
# ──────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT    NOT NULL,
            email     TEXT    NOT NULL UNIQUE,
            phone     TEXT    NOT NULL,
            password  TEXT    NOT NULL,
            created_at TEXT   DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS doctors (
            doctor_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name           TEXT NOT NULL,
            specialization TEXT NOT NULL,
            available_from TEXT NOT NULL,
            available_to   TEXT NOT NULL,
            fee            INTEGER DEFAULT 500
        );

        CREATE TABLE IF NOT EXISTS appointments (
            appointment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id        INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
            doctor_id      INTEGER NOT NULL REFERENCES doctors(doctor_id) ON DELETE CASCADE,
            date           TEXT NOT NULL,
            time_slot      TEXT NOT NULL,
            status         TEXT NOT NULL DEFAULT 'confirmed',
            notes          TEXT,
            created_at     TEXT DEFAULT (datetime('now')),
            UNIQUE(doctor_id, date, time_slot)
        );
    """)

    # Seed doctors
    c.execute("SELECT COUNT(*) FROM doctors")
    if c.fetchone()[0] == 0:
        doctors = [
            ("Dr. Aryan Mehta",    "Cardiologist",     "09:00", "17:00", 800),
            ("Dr. Priya Sharma",   "Dermatologist",    "10:00", "18:00", 600),
            ("Dr. Rahul Gupta",    "Neurologist",      "08:00", "16:00", 900),
            ("Dr. Sneha Patel",    "Orthopedist",      "09:00", "15:00", 700),
            ("Dr. Vikram Nair",    "General Physician","08:00", "20:00", 400),
            ("Dr. Ananya Joshi",   "Gynecologist",     "10:00", "17:00", 750),
            ("Dr. Karan Malhotra", "Psychiatrist",     "11:00", "19:00", 850),
        ]
        c.executemany(
            "INSERT INTO doctors (name, specialization, available_from, available_to, fee) VALUES (?,?,?,?,?)",
            doctors
        )

    conn.commit()
    conn.close()

def hash_password(pwd):
    return hashlib.sha256(pwd.encode()).hexdigest()

# ──────────────────────────────────────────────
#  AUTH DECORATOR
# ──────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return decorated

# ──────────────────────────────────────────────
#  PAGE ROUTES
# ──────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

# ──────────────────────────────────────────────
#  AUTH APIs
# ──────────────────────────────────────────────
@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json()
    name  = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    pwd   = data.get("password") or ""

    if not all([name, email, phone, pwd]):
        return jsonify({"error": "All fields are required"}), 400
    if len(pwd) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    if "@" not in email or "." not in email:
        return jsonify({"error": "Invalid email format"}), 400
    if not phone.isdigit() or len(phone) < 10:
        return jsonify({"error": "Invalid phone number"}), 400

    try:
        conn = get_db()
        conn.execute(
            "INSERT INTO users (name, email, phone, password) VALUES (?,?,?,?)",
            (name, email, phone, hash_password(pwd))
        )
        conn.commit()
        conn.close()
        return jsonify({"message": "Registration successful"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "Email already registered"}), 409

@app.route("/api/login", methods=["POST"])
def login():
    data  = request.get_json()
    email = (data.get("email") or "").strip().lower()
    pwd   = data.get("password") or ""

    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE email=? AND password=?",
        (email, hash_password(pwd))
    ).fetchone()
    conn.close()

    if not user:
        return jsonify({"error": "Invalid email or password"}), 401

    session["user_id"] = user["user_id"]
    session["name"]    = user["name"]
    return jsonify({"message": "Login successful", "name": user["name"]}), 200

@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"}), 200

@app.route("/api/me")
def me():
    if "user_id" not in session:
        return jsonify({"logged_in": False}), 200
    return jsonify({"logged_in": True, "name": session["name"], "user_id": session["user_id"]}), 200

# ──────────────────────────────────────────────
#  DOCTORS API
# ──────────────────────────────────────────────
@app.route("/api/doctors")
def get_doctors():
    conn = get_db()
    doctors = conn.execute("SELECT * FROM doctors ORDER BY name").fetchall()
    conn.close()
    return jsonify([dict(d) for d in doctors])

# ──────────────────────────────────────────────
#  APPOINTMENTS APIs
# ──────────────────────────────────────────────
@app.route("/api/appointments", methods=["POST"])
@login_required
def book_appointment():
    data      = request.get_json()
    doctor_id = data.get("doctor_id")
    date      = (data.get("date") or "").strip()
    time_slot = (data.get("time_slot") or "").strip()
    notes     = (data.get("notes") or "").strip()

    if not all([doctor_id, date, time_slot]):
        return jsonify({"error": "Doctor, date and time slot are required"}), 400

    # Validate date not in past
    try:
        appt_date = datetime.strptime(date, "%Y-%m-%d").date()
        if appt_date < datetime.today().date():
            return jsonify({"error": "Cannot book appointments in the past"}), 400
    except ValueError:
        return jsonify({"error": "Invalid date format"}), 400

    try:
        conn = get_db()
        conn.execute(
            "INSERT INTO appointments (user_id, doctor_id, date, time_slot, notes) VALUES (?,?,?,?,?)",
            (session["user_id"], doctor_id, date, time_slot, notes)
        )
        conn.commit()
        conn.close()
        return jsonify({"message": "Appointment booked successfully"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "This time slot is already booked. Please choose another."}), 409

@app.route("/api/appointments")
@login_required
def get_appointments():
    conn = get_db()
    rows = conn.execute("""
        SELECT a.appointment_id, a.date, a.time_slot, a.status, a.notes, a.created_at,
               d.name AS doctor_name, d.specialization, d.fee
        FROM appointments a
        JOIN doctors d ON a.doctor_id = d.doctor_id
        WHERE a.user_id = ?
        ORDER BY a.date DESC, a.time_slot DESC
    """, (session["user_id"],)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route("/api/appointments/<int:appt_id>", methods=["PUT"])
@login_required
def update_appointment(appt_id):
    data      = request.get_json()
    date      = (data.get("date") or "").strip()
    time_slot = (data.get("time_slot") or "").strip()
    notes     = (data.get("notes") or "").strip()

    if not all([date, time_slot]):
        return jsonify({"error": "Date and time slot required"}), 400

    try:
        appt_date = datetime.strptime(date, "%Y-%m-%d").date()
        if appt_date < datetime.today().date():
            return jsonify({"error": "Cannot reschedule to a past date"}), 400
    except ValueError:
        return jsonify({"error": "Invalid date format"}), 400

    try:
        conn = get_db()
        result = conn.execute(
            "UPDATE appointments SET date=?, time_slot=?, notes=? WHERE appointment_id=? AND user_id=?",
            (date, time_slot, notes, appt_id, session["user_id"])
        )
        conn.commit()
        conn.close()
        if result.rowcount == 0:
            return jsonify({"error": "Appointment not found"}), 404
        return jsonify({"message": "Appointment updated"}), 200
    except sqlite3.IntegrityError:
        return jsonify({"error": "This slot is already taken by another booking"}), 409

@app.route("/api/appointments/<int:appt_id>", methods=["DELETE"])
@login_required
def cancel_appointment(appt_id):
    conn = get_db()
    result = conn.execute(
        "UPDATE appointments SET status='cancelled' WHERE appointment_id=? AND user_id=?",
        (appt_id, session["user_id"])
    )
    conn.commit()
    conn.close()
    if result.rowcount == 0:
        return jsonify({"error": "Appointment not found"}), 404
    return jsonify({"message": "Appointment cancelled"}), 200

@app.route("/api/slots")
def get_slots():
    doctor_id = request.args.get("doctor_id")
    date      = request.args.get("date")
    if not doctor_id or not date:
        return jsonify({"error": "doctor_id and date required"}), 400

    conn = get_db()
    doctor = conn.execute("SELECT * FROM doctors WHERE doctor_id=?", (doctor_id,)).fetchone()
    if not doctor:
        conn.close()
        return jsonify({"error": "Doctor not found"}), 404

    booked = {r["time_slot"] for r in conn.execute(
        "SELECT time_slot FROM appointments WHERE doctor_id=? AND date=? AND status!='cancelled'",
        (doctor_id, date)
    ).fetchall()}
    conn.close()

    # Generate 30-min slots
    slots = []
    start = datetime.strptime(doctor["available_from"], "%H:%M")
    end   = datetime.strptime(doctor["available_to"], "%H:%M")
    cur   = start
    from datetime import timedelta
    while cur < end:
        label = cur.strftime("%I:%M %p")
        val   = cur.strftime("%H:%M")
        slots.append({"slot": val, "label": label, "booked": val in booked})
        cur += timedelta(minutes=30)
    return jsonify(slots)

# ──────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
