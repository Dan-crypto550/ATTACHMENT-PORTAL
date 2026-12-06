import csv
import json
import os
import sqlite3
from datetime import datetime
from io import BytesIO, StringIO
from flask import (
    Flask,
    request,
    redirect,
    url_for,
    session,
    send_file,
    Response,
)
from markupsafe import escape
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "ktcm-2026-change-in-production")

DB = "ktcm_new.db"
UP = "uploads"
os.makedirs(UP, exist_ok=True)
ALLOWED = {"pdf", "png", "jpg", "jpeg", "doc", "docx"}
MAX_ADMINS = 2
WELCOME_TAG = "welcome to the attachment management portal system"

COURSES = [
    "ICT & Computer Science",
    "Electrical & Electronics Engineering",
    "Mechanical Engineering",
    "Automotive Engineering",
    "Building & Construction Technology",
    "Plumbing Technology",
    "Welding & Fabrication",
    "Carpentry & Joinery",
    "Business Studies / Business Management",
    "Accountancy",
    "Supply Chain Management",
    "Human Resource Management",
    "Hospitality & Catering Management",
    "Agriculture",
    "Fashion Design & Garment Making",
    "Hairdressing & Beauty Therapy",
    "Social Work & Community Development",
    "Early Childhood Development Education (ECDE)",
    "Mass Communication / Journalism",
]

EXAM = [
    "CDACC Level 6",
    "CDACC Level 5",
    "CDACC Level 4",
    "KNEC Diploma",
    "KNEC Certificate",
    "NITA Grade I",
    "NITA Grade II",
    "KASNEB - CPA / ATD",
    "Other",
]

COMP = {
    "ICT & Computer Science": [
        "Network Configuration",
        "System Maintenance",
        "Software Installation",
        "User Support",
        "Data Entry",
        "Web Development",
    ]
}
DEF_COMP = [
    "General Duties",
    "Customer Service",
    "Record Keeping",
    "Office Support",
    "Field Work",
    "Report Writing",
]

TABLES_WITH_ADM_NO = [
    "students",
    "logs",
    "supervisor_remarks",
    "documents",
    "assessments",
    "student_profile",
    "host_recs",
    "assignments",
    "student_verifications",
    "student_host_feedback",
    "introduction_letters",
    "host_certificates",
    "student_clearance",
    "student_skills_challenges",
    "student_final_reports",
    "student_supervisor_responses",
    "student_attendance",
    "student_rules_compliance",
]


def allowed(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_column(conn: sqlite3.Connection, table: str, column: str, col_type: str) -> None:
    cols = [row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if cols and column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")


def init_db() -> None:
    conn = db()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS students (
                adm_no TEXT PRIMARY KEY,
                full_name TEXT,
                department TEXT,
                exam_body TEXT,
                host_company TEXT,
                password_hash TEXT,
                email TEXT,
                phone TEXT
            );
            CREATE TABLE IF NOT EXISTS student_verifications (
                adm_no TEXT PRIMARY KEY,
                status TEXT DEFAULT 'Pending',
                verified_by TEXT,
                verified_at TEXT,
                notes TEXT
            );
            CREATE TABLE IF NOT EXISTS student_clearance (
                adm_no TEXT PRIMARY KEY,
                clearance_status TEXT DEFAULT 'In Progress',
                cleared_by TEXT,
                cleared_at TEXT,
                clearance_notes TEXT
            );
            CREATE TABLE IF NOT EXISTS staff (
                service_no TEXT PRIMARY KEY,
                full_name TEXT,
                role TEXT,
                department TEXT,
                password_hash TEXT,
                id_number TEXT,
                email TEXT,
                phone TEXT
            );
            CREATE TABLE IF NOT EXISTS admins (
                admin_id TEXT PRIMARY KEY,
                full_name TEXT,
                password_hash TEXT,
                email TEXT,
                phone TEXT
            );
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                adm_no TEXT,
                log_date TEXT,
                competency TEXT,
                task_description TEXT,
                hours INTEGER,
                status TEXT DEFAULT 'Pending',
                verified_at TEXT,
                verified_by TEXT,
                supervisor_name TEXT,
                supervisor_email TEXT,
                supervisor_company TEXT,
                supervisor_remark TEXT,
                supervisor_rating TEXT
            );
            CREATE TABLE IF NOT EXISTS supervisors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                supervisor_name TEXT,
                company_name TEXT,
                company_email TEXT UNIQUE,
                supervisor_phone TEXT,
                supervisor_position TEXT,
                password_hash TEXT
            );
            CREATE TABLE IF NOT EXISTS supervisor_remarks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                adm_no TEXT,
                supervisor_name TEXT,
                supervisor_email TEXT,
                company_name TEXT,
                remark_date TEXT,
                overall_rating TEXT,
                remarks TEXT,
                recommendation TEXT
            );
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                adm_no TEXT,
                student_name TEXT,
                doc_type TEXT,
                doc_title TEXT,
                filename TEXT,
                original_name TEXT
            );
            CREATE TABLE IF NOT EXISTS assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                adm_no TEXT,
                student_name TEXT,
                assessor_name TEXT,
                assessor_role TEXT,
                visit_date TEXT,
                overall_score INTEGER,
                overall_grade TEXT,
                comments TEXT
            );
            CREATE TABLE IF NOT EXISTS student_profile (
                adm_no TEXT PRIMARY KEY,
                id_number TEXT,
                year_semester TEXT,
                next_kin TEXT,
                next_phone TEXT,
                host_county TEXT,
                host_town TEXT,
                host_building TEXT,
                host_dept TEXT,
                sup_name TEXT,
                sup_title TEXT,
                sup_phone TEXT,
                sup_email TEXT,
                insurance TEXT,
                start_date TEXT,
                end_date TEXT,
                county TEXT
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                from_id TEXT,
                from_name TEXT,
                message TEXT,
                created_at TEXT,
                reply TEXT
            );
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                body TEXT,
                created_at TEXT,
                is_broadcast INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS host_recs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                adm_no TEXT,
                student_name TEXT,
                company_name TEXT,
                supervisor_name TEXT,
                letter_body TEXT,
                rating TEXT,
                recommendation TEXT,
                issued_date TEXT,
                ref_no TEXT
            );
            CREATE TABLE IF NOT EXISTS assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_id TEXT,
                staff_name TEXT,
                adm_no TEXT,
                student_name TEXT,
                assigned_at TEXT
            );
            CREATE TABLE IF NOT EXISTS student_host_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                adm_no TEXT,
                student_name TEXT,
                host_company TEXT,
                rating TEXT,
                remark TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS introduction_letters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                adm_no TEXT,
                student_name TEXT,
                title TEXT,
                filename TEXT,
                original_name TEXT,
                uploaded_by TEXT,
                uploaded_at TEXT
            );
            CREATE TABLE IF NOT EXISTS host_certificates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                adm_no TEXT,
                student_name TEXT,
                company_name TEXT,
                supervisor_name TEXT,
                supervisor_email TEXT,
                certificate_text TEXT,
                rating TEXT,
                verified_status TEXT DEFAULT 'Verified by Host',
                verified_at TEXT,
                issued_date TEXT,
                cert_ref TEXT
            );
            CREATE TABLE IF NOT EXISTS student_skills_challenges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                adm_no TEXT,
                entry_date TEXT,
                skills_acquired TEXT,
                challenges_encountered TEXT,
                how_resolved TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS student_final_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                adm_no TEXT,
                report_title TEXT,
                executive_summary TEXT,
                key_learnings TEXT,
                recommendations TEXT,
                report_filename TEXT,
                report_original_name TEXT,
                status TEXT DEFAULT 'Submitted',
                submitted_at TEXT
            );
            CREATE TABLE IF NOT EXISTS student_supervisor_responses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                adm_no TEXT,
                reference_note TEXT,
                response_text TEXT,
                correction_action TEXT,
                responded_at TEXT
            );
            CREATE TABLE IF NOT EXISTS student_attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                adm_no TEXT,
                att_date TEXT,
                status TEXT DEFAULT 'Present',
                time_in TEXT,
                time_out TEXT,
                notes TEXT
            );
            CREATE TABLE IF NOT EXISTS student_rules_compliance (
                adm_no TEXT PRIMARY KEY,
                agreed_rules INTEGER DEFAULT 0,
                rules_notes TEXT,
                updated_at TEXT
            );
            """
        )
        for table in TABLES_WITH_ADM_NO:
            ensure_column(conn, table, "adm_no", "TEXT")
        ensure_column(conn, "staff", "department", "TEXT")

        admin_count = conn.execute("SELECT COUNT(*) FROM admins").fetchone()[0]
        if admin_count == 0:
            conn.execute(
                "INSERT INTO admins (admin_id, full_name, password_hash, email, phone) VALUES (?,?,?,?,?)",
                (
                    "ADMIN001",
                    "KTCM System Administrator",
                    generate_password_hash("admin123"),
                    "admin@ktcm.ac.ke",
                    "0700000000",
                ),
            )
        conn.commit()
    finally:
        conn.close()


init_db()


def logged_in() -> bool:
    return "user_id" in session


def is_admin() -> bool:
    return session.get("role") == "admin"


def get_admin_count(conn=None) -> int:
    own = conn is None
    if own:
        conn = db()
    try:
        return conn.execute("SELECT COUNT(*) FROM admins").fetchone()[0]
    finally:
        if own:
            conn.close()


def get_admin_profile(admin_id: str):
    conn = db()
    try:
        return conn.execute(
            "SELECT admin_id, full_name, email, phone FROM admins WHERE admin_id=?",
            (admin_id,),
        ).fetchone()
    finally:
        conn.close()


def opts(items, selected=None) -> str:
    parts = []
    for item in items:
        esc_item = str(escape(item))
        sel = " selected" if selected == item else ""
        parts.append(f"<option value='{esc_item}'{sel}>{esc_item}</option>")
    return "".join(parts)


def get_student_stats(adm: str):
    conn = db()
    try:
        student = conn.execute("SELECT * FROM students WHERE adm_no=?", (adm,)).fetchone()
        if not student:
            return None, [], 0, 0, 0
        logs = conn.execute(
            "SELECT * FROM logs WHERE adm_no=? ORDER BY log_date ASC, id ASC", (adm,)
        ).fetchall()
        total = conn.execute(
            "SELECT COALESCE(SUM(hours), 0) FROM logs WHERE adm_no=?", (adm,)
        ).fetchone()[0]
        verified = conn.execute(
            "SELECT COALESCE(SUM(hours), 0) FROM logs WHERE adm_no=? AND status='Approved'",
            (adm,),
        ).fetchone()[0]
        pending = conn.execute(
            "SELECT COALESCE(SUM(hours), 0) FROM logs WHERE adm_no=? AND status='Pending'",
            (adm,),
        ).fetchone()[0]
        return student, logs, total, verified, pending
    finally:
        conn.close()


def get_student_lecturers(adm: str):
    conn = db()
    try:
        rows = conn.execute(
            """
            SELECT a.staff_id, a.staff_name, a.assigned_at, s.role, s.department, s.email, s.phone
            FROM assignments a
            LEFT JOIN staff s ON a.staff_id = s.service_no
            WHERE a.adm_no=?
            ORDER BY a.assigned_at DESC, a.id DESC
            """,
            (adm,),
        ).fetchall()
        return rows
    finally:
        conn.close()


def build_host_certificate_html(cert_row, student_row=None) -> str:
    adm_no = cert_row["adm_no"]
    st_name = (student_row["full_name"] if student_row else "") or cert_row["student_name"] or adm_no
    dept = (student_row["department"] if student_row else "") or "Not Specified"
    host_org = cert_row["company_name"] or (student_row["host_company"] if student_row else "") or "Host Organization"
    sup_name = cert_row["supervisor_name"] or "Host Supervisor"
    rating = cert_row["rating"] or "Satisfactory"
    ver_status = cert_row["verified_status"] or "Verified by Host"
    ver_at = cert_row["verified_at"] or cert_row["issued_date"] or ""
    cert_ref = cert_row["cert_ref"] or f"HOST-CERT-{cert_row['id']}"
    body_text = cert_row["certificate_text"] or ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Host Certificate of Completion - {escape(adm_no)}</title>
<style>
  *{{box-sizing:border-box}}
  body{{font-family:Georgia,'Times New Roman',serif;margin:0;padding:20px;background:#e5e7eb;color:#111827}}
  .sheet{{max-width:860px;margin:0 auto;background:#fff;border:6px solid #0f5132;outline:3px solid #ffc107;padding:30px;border-radius:8px}}
  .top{{text-align:center;border-bottom:2px solid #0f5132;padding-bottom:12px;margin-bottom:18px}}
  .top h1{{margin:0;font-size:21px;color:#0f5132}}
  .top h2{{margin:8px 0 0;font-size:17px;text-transform:uppercase;color:#111827}}
  .meta{{display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;background:#f9fafb;padding:10px 14px;border:1px solid #d1d5db;border-radius:6px;font-size:13px;margin-bottom:16px}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px;margin-bottom:16px}}
  .box{{border:1px solid #e5e7eb;background:#fafafa;padding:10px 12px;border-radius:6px}}
  .box small{{display:block;font-size:11px;text-transform:uppercase;color:#4b5563;font-family:Arial,sans-serif;font-weight:bold}}
  .box span{{font-size:14px;font-weight:bold;color:#111827}}
  .cert-body{{background:#f0fdf4;border-left:4px solid #0f5132;padding:14px 16px;font-size:14px;line-height:1.6;margin:16px 0 22px;white-space:pre-line}}
  .sigs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:20px;margin-top:20px}}
  .sig{{border:1px solid #d1d5db;border-radius:8px;padding:14px}}
  .sig h4{{margin:0 0 8px;font-size:13px;color:#0f5132;font-family:Arial,sans-serif}}
  .sig p{{margin:4px 0;font-size:12px;color:#374151;font-family:Arial,sans-serif}}
  .line{{border-bottom:1.5px solid #111827;height:26px;margin:10px 0 4px}}
  .actions{{max-width:860px;margin:0 auto 14px;display:flex;gap:10px;flex-wrap:wrap}}
  button.btn{{background:#0f5132;color:#fff;border:none;padding:10px 16px;border-radius:7px;font-weight:bold;cursor:pointer;font-family:Arial,sans-serif}}
  a.btn{{display:inline-block;padding:10px 14px;background:#fff;color:#0f5132;border:1px solid #0f5132;border-radius:7px;text-decoration:none;font-weight:bold;font-family:Arial,sans-serif}}
  @media print{{body{{background:#fff;padding:0}}.actions{{display:none}}}}
</style>
</head>
<body>
  <div class="actions">
    <button class="btn" onclick="window.print()">Print / Save as PDF</button>
    <a class="btn" href="javascript:history.back()">Back</a>
  </div>
  <div class="sheet">
    <div class="top">
      <h1>{escape(host_org)}</h1>
      <h2>Host Certificate of Attachment Completion &amp; Verification</h2>
    </div>
    <div class="meta">
      <span><b>Certificate Ref:</b> {escape(cert_ref)}</span>
      <span><b>Status:</b> {escape(ver_status)} ({escape(ver_at)})</span>
      <span><b>Rating:</b> {escape(rating)}</span>
    </div>
    <div class="grid">
      <div class="box"><small>Student Full Name</small><span>{escape(st_name)}</span></div>
      <div class="box"><small>Admission Number</small><span>{escape(adm_no)}</span></div>
      <div class="box"><small>Department / Course</small><span>{escape(dept)}</span></div>
      <div class="box"><small>Host Supervisor</small><span>{escape(sup_name)}</span></div>
    </div>
    <div class="cert-body">{escape(body_text)}</div>
    <div class="sigs">
      <div class="sig">
        <h4>Host Supervisor Verification &amp; Signature</h4>
        <p><b>Name:</b> {escape(sup_name)}</p>
        <p><b>Verification Status:</b> {escape(ver_status)}</p>
        <div class="line"></div>
        <p>Host Supervisor Signature, Stamp &amp; Date</p>
      </div>
      <div class="sig">
        <h4>Student Acknowledgement</h4>
        <p><b>Name:</b> {escape(st_name)} ({escape(adm_no)})</p>
        <div class="line"></div>
        <p>Student Signature &amp; Date</p>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_completion_certificate_html(adm_no: str) -> str:
    student, logs, total_hrs, approved_hrs, pending_hrs = get_student_stats(adm_no)
    lecturers = get_student_lecturers(adm_no)
    conn = db()
    try:
        prof = conn.execute("SELECT * FROM student_profile WHERE adm_no=?", (adm_no,)).fetchone()
        remark = conn.execute(
            "SELECT * FROM supervisor_remarks WHERE adm_no=? ORDER BY id DESC LIMIT 1",
            (adm_no,),
        ).fetchone()
        host_cert = conn.execute(
            "SELECT * FROM host_certificates WHERE adm_no=? ORDER BY id DESC LIMIT 1",
            (adm_no,),
        ).fetchone()
        clr = conn.execute(
            "SELECT * FROM student_clearance WHERE adm_no=?",
            (adm_no,),
        ).fetchone()
    finally:
        conn.close()

    st_name = student["full_name"] if student else adm_no
    dept = (student["department"] if student else "") or "Not Specified"
    exam_body = (student["exam_body"] if student else "") or "Not Specified"
    host_org = (
        (host_cert["company_name"] if host_cert and host_cert["company_name"] else "")
        or (student["host_company"] if student else "")
        or "Not Specified"
    )
    id_no = (prof["id_number"] if prof and prof["id_number"] else "") or "________________________"
    start_dt = (prof["start_date"] if prof and prof["start_date"] else "") or "____/____/2026"
    end_dt = (prof["end_date"] if prof and prof["end_date"] else "") or "____/____/2026"
    host_town = (prof["host_town"] if prof and prof["host_town"] else "") or "Not Specified"
    host_dept = (prof["host_dept"] if prof and prof["host_dept"] else "") or "General"
    sup_name = (
        (host_cert["supervisor_name"] if host_cert and host_cert["supervisor_name"] else "")
        or (remark["supervisor_name"] if remark and remark["supervisor_name"] else "")
        or (prof["sup_name"] if prof and prof["sup_name"] else "")
        or "Host Supervisor"
    )
    sup_phone = (prof["sup_phone"] if prof and prof["sup_phone"] else "") or "-"
    lec_names = ", ".join(
        [f"{r['staff_name']} ({r['staff_id']})" for r in lecturers]
    ) or "Assigned Assessor"
    rating = (
        (host_cert["rating"] if host_cert and host_cert["rating"] else "")
        or (remark["overall_rating"] if remark and remark["overall_rating"] else "")
        or "Satisfactory"
    )
    clr_status = (clr["clearance_status"] if clr and clr["clearance_status"] else "In Progress")
    recommendation = (
        f"{clr_status}"
        + (f" ({clr['cleared_by']} on {clr['cleared_at']})" if clr and clr["cleared_by"] else "")
    )
    issued_on = datetime.now().strftime("%Y-%m-%d")
    cert_ref = f"KTCM-ATT-{adm_no}-{datetime.now().strftime('%Y%m%d')}"
    host_cert_note = (
        f"<div class='stmt'><b>Host Certificate Note ({escape(host_cert['cert_ref'] or '')}):</b> "
        f"{escape(host_cert['certificate_text'] or '')}</div>"
        if host_cert
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>KTCM Attachment Completion Certificate - {escape(adm_no)}</title>
<style>
  *{{box-sizing:border-box}}
  body{{font-family:Georgia,'Times New Roman',serif;margin:0;padding:20px;background:#e5e7eb;color:#111827}}
  .sheet{{max-width:880px;margin:0 auto;background:#fff;border:6px solid #0f5132;outline:3px solid #ffc107;padding:32px;border-radius:8px}}
  .top{{text-align:center;border-bottom:2px solid #0f5132;padding-bottom:14px;margin-bottom:20px}}
  .top h1{{margin:0;font-size:22px;color:#0f5132;letter-spacing:0.5px}}
  .top .motto{{font-style:italic;color:#b45309;font-size:14px;margin:4px 0}}
  .top .doc-title{{margin:10px 0 0;font-size:18px;font-weight:bold;text-transform:uppercase;color:#111827}}
  .meta-top{{display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;font-size:13px;background:#f9fafb;padding:10px 14px;border:1px solid #d1d5db;border-radius:6px;margin-bottom:18px}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px;margin-bottom:18px}}
  .field{{border:1px solid #e5e7eb;background:#fafafa;padding:10px 12px;border-radius:6px}}
  .field small{{display:block;font-size:11px;text-transform:uppercase;color:#4b5563;font-family:Arial,sans-serif;font-weight:bold}}
  .field span{{font-size:14px;font-weight:bold;color:#111827;word-break:break-word}}
  .stmt{{font-size:14px;line-height:1.6;margin:16px 0 18px;padding:12px 14px;border-left:4px solid #0f5132;background:#f0fdf4}}
  .sig-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:20px;margin-top:20px}}
  .sig-box{{border:1px solid #d1d5db;border-radius:8px;padding:14px;background:#fff}}
  .sig-box h4{{margin:0 0 8px;font-size:13px;color:#0f5132;font-family:Arial,sans-serif;text-transform:uppercase}}
  .sig-box p{{margin:4px 0;font-size:12px;color:#374151;font-family:Arial,sans-serif}}
  .sig-line{{border-bottom:1.5px solid #111827;height:28px;margin:10px 0 4px}}
  .actions{{max-width:880px;margin:0 auto 14px;display:flex;gap:10px;flex-wrap:wrap}}
  button.print-btn{{background:#0f5132;color:#fff;border:none;padding:10px 16px;border-radius:7px;font-weight:bold;cursor:pointer;font-family:Arial,sans-serif}}
  a.back-link{{display:inline-block;padding:10px 14px;background:#fff;color:#0f5132;border:1px solid #0f5132;border-radius:7px;text-decoration:none;font-weight:bold;font-family:Arial,sans-serif}}
  @media print{{
    body{{background:#fff;padding:0}}
    .actions{{display:none}}
    .sheet{{border:4px solid #0f5132;outline:2px solid #ffc107;padding:22px}}
  }}
</style>
</head>
<body>
  <div class="actions">
    <button class="print-btn" onclick="window.print()">Print / Save as PDF</button>
    <a class="back-link" href="/downloads">Back to Summary &amp; Downloads</a>
  </div>
  <div class="sheet">
    <div class="top">
      <h1>KIHARU TECHNICAL COLLEGE MURANGA (KTCM)</h1>
      <div class="motto">Quality Service is our utmost Quest</div>
      <div class="doc-title">Industrial Attachment Completion Certificate &amp; Sign-Off Sheet</div>
    </div>

    <div class="meta-top">
      <span><b>Certificate Ref:</b> {escape(cert_ref)}</span>
      <span><b>Date Issued:</b> {escape(issued_on)}</span>
      <span><b>Examining Body:</b> {escape(exam_body)}</span>
    </div>

    <div class="grid">
      <div class="field"><small>Student Full Name</small><span>{escape(st_name)}</span></div>
      <div class="field"><small>Admission Number</small><span>{escape(adm_no)}</span></div>
      <div class="field"><small>National ID Number</small><span>{escape(id_no)}</span></div>
      <div class="field"><small>Course / Department</small><span>{escape(dept)}</span></div>
      <div class="field"><small>Host Organization</small><span>{escape(host_org)}</span></div>
      <div class="field"><small>Host Town &amp; Department</small><span>{escape(host_town)} &middot; {escape(host_dept)}</span></div>
      <div class="field"><small>Attachment Period</small><span>{escape(start_dt)} to {escape(end_dt)}</span></div>
      <div class="field"><small>Hours Summary</small><span>{approved_hrs} Approved / {total_hrs} Total Logged (Target: 480h)</span></div>
      <div class="field"><small>Host Supervisor</small><span>{escape(sup_name)} ({escape(sup_phone)})</span></div>
      <div class="field"><small>Assigned College Lecturer(s)</small><span>{escape(lec_names)}</span></div>
      <div class="field"><small>Supervisor Rating</small><span>{escape(rating)}</span></div>
      <div class="field"><small>Clearance Status</small><span>{escape(recommendation)}</span></div>
    </div>

    <div class="stmt">
      This certifies that <b>{escape(st_name)}</b> (Admission No: <b>{escape(adm_no)}</b>) of the
      <b>{escape(dept)}</b> department has undertaken industrial attachment at <b>{escape(host_org)}</b>,
      recording <b>{total_hrs}</b> total hours (<b>{approved_hrs}</b> approved, <b>{pending_hrs}</b> pending).
      All required sections below must be signed and stamped/dated by the authorized signatories.
    </div>
    {host_cert_note}

    <div class="sig-grid">
      <div class="sig-box">
        <h4>1. Student Declaration</h4>
        <p><b>Name:</b> {escape(st_name)} ({escape(adm_no)})</p>
        <div class="sig-line"></div>
        <p>Student Signature &amp; Date</p>
      </div>
      <div class="sig-box">
        <h4>2. Host Organization Supervisor</h4>
        <p><b>Name:</b> {escape(sup_name)}</p>
        <p><b>Organization:</b> {escape(host_org)}</p>
        <div class="sig-line"></div>
        <p>Host Supervisor Signature, Stamp &amp; Date</p>
      </div>
      <div class="sig-box">
        <h4>3. College Lecturer / Assessor</h4>
        <p><b>Assessor(s):</b> {escape(lec_names)}</p>
        <div class="sig-line"></div>
        <p>Assessor Signature &amp; Date</p>
      </div>
      <div class="sig-box">
        <h4>4. Attachment Coordinator / Principal</h4>
        <p><b>Institution:</b> Kiharu Technical College Muranga</p>
        <div class="sig-line"></div>
        <p>Authorized Official Signature, Stamp &amp; Date</p>
      </div>
    </div>
  </div>
</body>
</html>"""


CSS = """
*{box-sizing:border-box}
body{font-family:Arial,sans-serif;margin:0;background:#f3f4f6;color:#1f2937;line-height:1.45}
header{background:#0f5132;color:#fff;padding:14px 20px;display:flex;flex-wrap:wrap;gap:14px;align-items:center;border-bottom:4px solid #ffc107}
header h1{font-size:clamp(16px,2.2vw,20px);margin:0}
header small{color:#fef08a;display:block;margin-top:2px}
.topbar{background:#fff;padding:10px 20px;display:flex;flex-wrap:wrap;gap:12px;align-items:center;font-size:13px;font-weight:700;border-bottom:1px solid #e5e7eb}
.topbar a{color:#0f5132;text-decoration:none;padding:4px 6px;border-radius:6px}
.topbar a:hover{background:#f0fdf4;text-decoration:underline}
.welcome-banner{background:#ecfdf5;border:1px solid #a7f3d0;border-left:5px solid #0f5132;border-radius:12px;padding:14px 18px;margin-bottom:16px}
.welcome-banner h2{margin:0 0 6px;font-size:17px;color:#065f46;text-transform:capitalize}
.role-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin-top:10px}
.role-chip{background:#fff;border:1px solid #d1fae5;border-radius:8px;padding:8px 10px;font-size:12px}
.role-chip b{color:#0f5132;display:block;margin-bottom:2px}
.box{max-width:560px;margin:24px auto;background:#fff;padding:24px;border-radius:14px;box-shadow:0 8px 24px rgba(0,0,0,.07)}
.card{background:#fff;border-radius:14px;padding:20px;margin-bottom:16px;box-shadow:0 4px 14px rgba(0,0,0,.05);overflow-x:auto}
.container{max-width:1180px;margin:20px auto;padding:0 16px}
input,select,textarea{width:100%;padding:11px;margin-top:6px;border:1px solid #d1d5db;border-radius:9px;font-size:14px;background:#f9fafb;transition:border-color .15s,background .15s}
input:focus,select:focus,textarea:focus{outline:none;border-color:#0f5132;background:#fff}
button{background:#0f5132;color:#fff;border:none;padding:12px 16px;width:100%;border-radius:9px;font-weight:700;margin-top:14px;cursor:pointer;font-size:14px;transition:opacity .15s}
button:hover{opacity:.93}
button.inline-btn{width:auto;margin-top:0;padding:7px 12px;font-size:12px}
label{font-weight:700;font-size:13px;margin-top:12px;display:block}
.err{background:#fef2f2;color:#991b1b;padding:12px;border-radius:9px;margin-bottom:12px;border:1px solid #fecaca}
.ok{background:#f0fdf4;color:#065f46;padding:12px;border-radius:9px;margin-bottom:12px;border:1px solid #bbf7d0}
table{width:100%;border-collapse:collapse;margin-top:12px;min-width:560px}
th,td{text-align:left;padding:10px;border-bottom:1px solid #e5e7eb;font-size:13px;vertical-align:top}
th{background:#0f5132;color:#fff}
.btn{display:inline-block;padding:10px 14px;border-radius:8px;text-decoration:none;font-weight:700;font-size:13px;margin-right:6px;margin-top:6px}
.hero{background:#0f5132;color:#fff;border-radius:14px;padding:24px}
.statgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:16px 0}
.stat{background:#fff;border-radius:12px;padding:16px;text-align:center;border:1px solid #e5e7eb}
.stat b{font-size:22px;color:#0f5132;display:block;margin-bottom:4px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}
.grid4{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin:14px 0}
.portal-card{background:#fff;border:1px solid #e5e7eb;border-top:4px solid #0f5132;border-radius:12px;padding:16px}
.portal-card h4{margin:0 0 6px 0;color:#0f5132}
.portal-card p{margin:0 0 12px 0;font-size:13px;color:#4b5563}
.meta-list{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;background:#f9fafb;padding:14px;border-radius:10px;border:1px solid #e5e7eb;margin-top:10px}
.meta-item small{display:block;color:#6b7280;font-size:11px;text-transform:uppercase;font-weight:700}
.meta-item span{font-size:14px;font-weight:700;color:#111827;word-break:break-word}
.footer{text-align:center;padding:18px;color:#6b7280;font-size:13px;margin-top:24px}
.logobadge{width:58px;height:58px;background:#fff;border-radius:50%;display:flex;align-items:center;justify-content:center;border:3px solid #ffc107;overflow:hidden;flex-shrink:0}
.badge{padding:3px 8px;border-radius:6px;font-size:12px;font-weight:700;display:inline-block}
.b-pend{background:#fef3c7;color:#92400e}
.b-app{background:#d1fae5;color:#065f46}
.b-rej{background:#fee2e2;color:#991b1b}
@media (max-width:640px){
  .box{margin:14px 12px;padding:18px}
  .card,.hero{padding:16px}
  .topbar{padding:10px 14px;gap:8px}
}
"""


def render_welcome_and_roles() -> str:
    if not logged_in():
        return ""
    active_role = (session.get("role") or "user").upper()
    active_name = session.get("name") or session.get("user_id") or "User"
    return (
        "<div class='welcome-banner'>"
        f"<h2>{escape(WELCOME_TAG)}</h2>"
        f"<p style='margin:0;font-size:13px;color:#1f2937'>Signed in as <b>{escape(active_name)}</b> &middot; Current Role: <b>{escape(active_role)}</b></p>"
        "<div class='role-strip'>"
        "<div class='role-chip'><b>Student</b>Updates details &amp; docs, logs daily tasks, records skills &amp; challenges, submits final report, responds to supervisor &amp; tracks attendance/rules.</div>"
        "<div class='role-chip'><b>Host Supervisor</b>Verifies student logbooks, writes &amp; verifies host certificate of completion, and submits evaluation remarks.</div>"
        "<div class='role-chip'><b>Lecturer / Staff</b>Reviews assigned students, verifies/approves daily log entries, and guides attachment progress.</div>"
        "<div class='role-chip'><b>Administrator</b>Registers attachees &amp; hosts, assigns companies &amp; lecturers, manages accounts/docs, monitors reports &amp; clearance.</div>"
        "</div></div>"
    )


def render_nav() -> str:
    if not logged_in():
        return (
            "<div class='topbar'>"
            "<span>Murang'a, Kenya</span>"
            "<a href='/'>Home</a>"
            "<a href='/login'>Student / Staff Login</a>"
            "<a href='/register'>Register</a>"
            "<a href='/supervisor/login'>Host Portal</a>"
            "<a href='/admin/login'>Admin Login</a>"
            "<a href='/admin/register'>Admin Register</a>"
            "</div>"
        )
    role = session.get("role", "")
    links = [
        f"<span>{escape(session.get('name', 'User'))} ({escape(role.upper())})</span>",
        "<a href='/dashboard'>Dashboard</a>",
    ]
    if role == "admin":
        links.extend(
            [
                "<a href='/portal?view=management'>Admin Hub</a>",
                "<a href='/portal?view=student'>Student View</a>",
                "<a href='/portal?view=staff'>Staff View</a>",
                "<a href='/supervisor/dashboard'>Host View</a>",
                "<a href='/downloads'>Summary &amp; Reports</a>",
            ]
        )
    elif role == "student":
        links.append("<a href='/portal'>My Attachment Portal</a>")
        links.append("<a href='/downloads'>Summary &amp; Downloads</a>")
    elif role == "supervisor":
        links.append("<a href='/supervisor/dashboard'>Host Workspace</a>")
    else:
        links.append("<a href='/portal'>Assessor Workspace</a>")
    links.append("<a href='/logout'>Logout</a>")
    return "<div class='topbar'>" + "".join(links) + "</div>"


def head(title: str) -> str:
    esc_title = str(escape(title))
    return (
        "<!DOCTYPE html><html><head><meta charset='UTF-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>{esc_title} - KTCM</title><style>{CSS}</style></head><body>"
        "<header><div class='logobadge'><img src='/logo.png' style='width:100%;height:100%;object-fit:contain' alt='KTCM'></div>"
        f"<div><h1>KIHARU TECHNICAL COLLEGE MURANGA (KTCM)</h1><small>Quality Service is our utmost Quest | {esc_title}</small></div></header>"
        + render_nav()
    )


def foot() -> str:
    return (
        "<div class='footer'>© 2026 Kiharu Technical College Muranga (KTCM) | CDACC - KNEC - NITA<br>"
        "Quality Service is our utmost Quest</div></body></html>"
    )


def simple_page(title: str, body: str) -> str:
    return head(title) + "<div class='box'>" + body + "</div>" + foot()


def render_admin_details_card(admin_row) -> str:
    if not admin_row:
        return ""
    admin_total = get_admin_count()
    return (
        "<div class='card'><h3>Administrator Account Details</h3>"
        "<div class='meta-list'>"
        f"<div class='meta-item'><small>Admin ID</small><span>{escape(admin_row['admin_id'])}</span></div>"
        f"<div class='meta-item'><small>Full Name</small><span>{escape(admin_row['full_name'])}</span></div>"
        f"<div class='meta-item'><small>Email</small><span>{escape(admin_row['email'] or 'Not set')}</span></div>"
        f"<div class='meta-item'><small>Phone</small><span>{escape(admin_row['phone'] or 'Not set')}</span></div>"
        f"<div class='meta-item'><small>Admin Slots Used</small><span>{admin_total} / {MAX_ADMINS}</span></div>"
        "</div></div>"
    )


def render_all_portals_switcher(active_view: str = "management") -> str:
    cards = [
        (
            "Admin Management Hub",
            "Attachees, hosts, assignments, accounts, docs, reports & clearance.",
            url_for("portal", view="management"),
            "management",
        ),
        (
            "Student Attachment Portal",
            "Details, logs, skills/challenges, final report, supervisor replies & attendance.",
            url_for("portal", view="student"),
            "student",
        ),
        (
            "Lecturer / Staff Portal",
            "Review assigned students, verify/approve daily log entries, and guide progress.",
            url_for("portal", view="staff"),
            "staff",
        ),
        (
            "Host Supervisor Portal",
            "Verify student logbooks, write & verify host completion certificates.",
            url_for("supervisor_dashboard"),
            "supervisor",
        ),
    ]
    out = "<div class='card'><h3>All Portals Switcher (Admin Enabled)</h3><div class='grid4'>"
    for title, desc, href, key in cards:
        border_style = "border-top-color:#ffc107" if active_view == key else ""
        out += (
            f"<div class='portal-card' style='{border_style}'>"
            f"<h4>{escape(title)}</h4>"
            f"<p>{escape(desc)}</p>"
            f"<a class='btn' style='background:#0f5132;color:#fff' href='{href}'>Open Portal</a>"
            "</div>"
        )
    out += "</div></div>"
    return out


def render_lecturer_assignments_card(rows, heading: str = "Assigned Lecturers & Assessors") -> str:
    html = f"<div class='card'><h3>{escape(heading)}</h3>"
    if not rows:
        html += "<p>No lecturer or assessor has been assigned to this student yet.</p></div>"
        return html
    html += "<table><thead><tr><th>Lecturer / Assessor</th><th>Service No</th><th>Role / Dept</th><th>Contact</th><th>Assigned</th></tr></thead><tbody>"
    for r in rows:
        role_dept = " / ".join([x for x in [r["role"], r["department"]] if x]) or "Assessor"
        contact = " &middot; ".join([x for x in [r["phone"], r["email"]] if x]) or "-"
        html += (
            f"<tr><td><b>{escape(r['staff_name'] or r['staff_id'])}</b></td>"
            f"<td>{escape(r['staff_id'])}</td>"
            f"<td>{escape(role_dept)}</td>"
            f"<td>{escape(contact)}</td>"
            f"<td>{escape(r['assigned_at'] or '-')}</td></tr>"
        )
    html += "</tbody></table></div>"
    return html


@app.route("/logo.png")
def logo():
    if os.path.exists("logo.png"):
        return send_file("logo.png", mimetype="image/png")
    if os.path.exists("logo.jpg"):
        return send_file("logo.jpg", mimetype="image/jpeg")
    try:
        from PIL import Image, ImageDraw, ImageFont

        img = Image.new("RGB", (300, 300), "#0f5132")
        draw = ImageDraw.Draw(img)
        draw.ellipse([8, 8, 292, 292], fill="white", outline="#ffc107", width=8)
        draw.ellipse([28, 28, 272, 272], outline="#0f5132", width=3)
        try:
            f1 = ImageFont.truetype("arial.ttf", 58)
            f2 = ImageFont.truetype("arial.ttf", 22)
            f3 = ImageFont.truetype("arial.ttf", 16)
        except Exception:
            f1 = f2 = f3 = ImageFont.load_default()
        draw.text((150, 105), "KTCM", fill="#0f5132", font=f1, anchor="mm")
        draw.text((150, 165), "KIHARU", fill="#0f5132", font=f2, anchor="mm")
        draw.text((150, 190), "TECHNICAL COLLEGE", fill="#0f5132", font=f3, anchor="mm")
        draw.text((150, 215), "MURANGA", fill="#b45309", font=f2, anchor="mm")
        buf = BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        return Response(buf.getvalue(), mimetype="image/png")
    except Exception:
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300">'
            '<rect width="300" height="300" fill="#0f5132"/>'
            '<circle cx="150" cy="150" r="130" fill="white" stroke="#ffc107" stroke-width="8"/>'
            '<text x="150" y="140" text-anchor="middle" font-size="52" font-weight="bold" fill="#0f5132">KTCM</text>'
            '<text x="150" y="175" text-anchor="middle" font-size="18" fill="#0f5132">KIHARU TECHNICAL</text>'
            '<text x="150" y="200" text-anchor="middle" font-size="18" fill="#b45309">MURANGA</text></svg>'
        )
        return Response(svg, mimetype="image/svg+xml")


@app.route("/")
@app.route("/index")
def index():
    html = head("Home") + "<div class='container'>"
    html += (
        "<div class='hero'><h2>KTCM Industrial Attachment Portal</h2>"
        "<p>A responsive workspace for Students, Lecturers, Host Supervisors, and Administrators "
        "to manage attachment profiles, daily logs, verifications, and completion certificates.</p>"
        "<a href='/login' class='btn' style='background:#ffc107;color:#0f5132'>Student / Staff Login</a>"
        "<a href='/supervisor/login' class='btn' style='background:#7c3aed;color:#fff'>Host Supervisor Login</a>"
        "<a href='/admin/login' class='btn' style='background:#fff;color:#0f5132'>Admin Login</a></div>"
    )
    html += (
        "<div class='statgrid'>"
        "<div class='stat'><b>480 hrs</b>Target Attachment</div>"
        "<div class='stat'><b>19+</b>College Programs</div>"
        "<div class='stat'><b>2 Max</b>Admin Accounts</div>"
        "<div class='stat'><b>1 Portal</b>Logs, Letters &amp; Certificates</div>"
        "</div>"
    )
    html += (
        "<div class='grid2'>"
        "<div class='card'><h3>How Attachment Tracking Works</h3>"
        "<ol><li><b>Create Account:</b> Students and lecturers register with essential details only.</li>"
        "<li><b>Download Intro Letter &amp; Log Tasks:</b> Get your introduction letter and record daily tasks.</li>"
        "<li><b>Verify &amp; Review:</b> Host supervisors, lecturers, and admins verify records and remarks.</li>"
        "<li><b>Issue &amp; Download Certificate:</b> Generate completion certificates with sign-off fields.</li></ol></div>"
        "<div class='card'><h3>Portal Roles Overview</h3>"
        "<ul><li><b>Student:</b> Updates details/docs, logs daily tasks, records skills/challenges, submits final report, responds to supervisor &amp; tracks attendance/rules.</li>"
        "<li><b>Host Supervisor:</b> Verifies student logbooks and writes/verifies host completion certificates.</li>"
        "<li><b>Lecturer / Staff:</b> Reviews assigned students and approves/rejects log entries.</li>"
        "<li><b>Administrator:</b> Registers attachees &amp; hosts, assigns companies &amp; lecturers, manages accounts/docs, monitors reports &amp; clearance.</li></ul></div>"
        "</div></div>"
    )
    return html + foot()


@app.route("/register", methods=["GET", "POST"])
def register():
    selected_role = request.values.get("role", "student")
    if request.method == "POST":
        role = request.form.get("role", "student")
        uid = request.form.get("user_id", "").strip()
        name = request.form.get("full_name", "").strip()
        pw = request.form.get("password", "")
        conf = request.form.get("confirm", "")
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()

        if len(pw) < 4 or pw != conf:
            return simple_page(
                "Register",
                "<div class='err'>Passwords must match and be at least 4 characters.</div><a href='/register'>Back</a>",
            )
        if not uid or not name:
            return simple_page(
                "Register",
                "<div class='err'>ID/Admission number and full name are required.</div><a href='/register'>Back</a>",
            )

        conn = db()
        try:
            if role == "student":
                dept = request.form.get("department", COURSES[0]).strip()
                exam_body = request.form.get("exam_body", EXAM[0]).strip()
                if conn.execute("SELECT 1 FROM students WHERE adm_no=?", (uid,)).fetchone():
                    return simple_page(
                        "Register",
                        "<div class='err'>That Admission Number is already registered.</div><a href='/register'>Back</a>",
                    )
                conn.execute(
                    """
                    INSERT INTO students (adm_no, full_name, department, exam_body, host_company, password_hash, email, phone)
                    VALUES (?,?,?,?,?,?,?,?)
                    """,
                    (
                        uid,
                        name,
                        dept,
                        exam_body,
                        "Not Assigned Yet",
                        generate_password_hash(pw),
                        email,
                        phone,
                    ),
                )
                conn.execute(
                    """
                    INSERT OR IGNORE INTO student_verifications (adm_no, status, verified_by, verified_at, notes)
                    VALUES (?,'Pending','','','')
                    """,
                    (uid,),
                )
                conn.execute(
                    """
                    INSERT OR IGNORE INTO student_clearance (adm_no, clearance_status, cleared_by, cleared_at, clearance_notes)
                    VALUES (?,'In Progress','','','')
                    """,
                    (uid,),
                )
                conn.commit()
                return redirect(url_for("login", msg="Student account created. Please sign in."))
            else:
                staff_role = request.form.get("staff_role", "Lecturer / Assessor").strip()
                staff_dept = request.form.get("department", COURSES[0]).strip()
                if staff_role in ("Admin", "Liaison Officer", "HOD"):
                    return simple_page(
                        "Register",
                        "<div class='err'>Administrative roles cannot be created here. Use Admin Register.</div><a href='/admin/register'>Go to Admin Register</a>",
                    )
                if conn.execute("SELECT 1 FROM staff WHERE service_no=?", (uid,)).fetchone():
                    return simple_page(
                        "Register",
                        "<div class='err'>That Service Number is already registered.</div><a href='/register'>Back</a>",
                    )
                conn.execute(
                    """
                    INSERT INTO staff (service_no, full_name, role, department, password_hash, id_number, email, phone)
                    VALUES (?,?,?,?,?,?,?,?)
                    """,
                    (
                        uid,
                        name,
                        staff_role,
                        staff_dept,
                        generate_password_hash(pw),
                        "",
                        email,
                        phone,
                    ),
                )
                conn.commit()
                return redirect(url_for("login", msg="Staff account created. Please sign in."))
        finally:
            conn.close()

    html = head("Create Account") + "<div class='box'><h2>Create Student or Lecturer Account</h2>"
    html += "<form method='POST' id='regForm'>"
    html += (
        "<label>Account Type</label>"
        f"<select name='role' id='roleSelect' onchange='toggleRoleFields()'>"
        f"<option value='student'{' selected' if selected_role == 'student' else ''}>Student</option>"
        f"<option value='staff'{' selected' if selected_role == 'staff' else ''}>Lecturer / Assessor</option>"
        "</select>"
    )
    html += "<label id='idLabel'>Admission Number *</label><input name='user_id' required>"
    html += "<label>Full Name *</label><input name='full_name' required>"

    html += (
        "<div id='studentFields'>"
        "<label>Course / Department *</label><select name='department'>" + opts(COURSES) + "</select>"
        "<label>Exam Body *</label><select name='exam_body'>" + opts(EXAM) + "</select>"
        "</div>"
    )

    html += (
        "<div id='staffFields' style='display:none'>"
        "<label>Staff Role *</label><select name='staff_role'>"
        "<option>Lecturer / Assessor</option><option>School Supervisor</option><option>Supervisor</option>"
        "</select>"
        "<label>Department *</label><select name='department'>" + opts(COURSES) + "</select>"
        "</div>"
    )

    html += "<label>Email *</label><input type='email' name='email' required>"
    html += "<label>Phone Number *</label><input name='phone' required>"
    html += "<label>Password *</label><input type='password' name='password' required>"
    html += "<label>Confirm Password *</label><input type='password' name='confirm' required>"
    html += "<button type='submit'>Create Account</button></form>"
    html += """
    <script>
    function toggleRoleFields(){
      var r = document.getElementById('roleSelect').value;
      var sf = document.getElementById('studentFields');
      var stf = document.getElementById('staffFields');
      var lbl = document.getElementById('idLabel');
      if(r === 'staff'){
        sf.style.display = 'none';
        stf.style.display = 'block';
        lbl.textContent = 'Service Number *';
      } else {
        sf.style.display = 'block';
        stf.style.display = 'none';
        lbl.textContent = 'Admission Number *';
      }
    }
    toggleRoleFields();
    </script>
    """
    html += "</div>"
    return html + foot()


@app.route("/admin/register", methods=["GET", "POST"])
def admin_register():
    conn = db()
    try:
        current_admins = conn.execute("SELECT admin_id, full_name, email FROM admins ORDER BY admin_id").fetchall()
        admin_count = len(current_admins)

        if request.method == "POST":
            if admin_count >= MAX_ADMINS:
                return simple_page(
                    "Admin Register",
                    f"<div class='err'>Maximum limit of {MAX_ADMINS} administrators has already been reached.</div>"
                    "<a class='btn' style='background:#0f5132;color:#fff' href='/admin/login'>Go to Admin Login</a>",
                )

            admin_id = request.form.get("admin_id", "").strip()
            full_name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip()
            phone = request.form.get("phone", "").strip()
            pw = request.form.get("password", "")
            conf = request.form.get("confirm", "")

            if not admin_id or not full_name:
                return simple_page(
                    "Admin Register",
                    "<div class='err'>Admin ID and Full Name are required.</div><a href='/admin/register'>Back</a>",
                )
            if len(pw) < 4 or pw != conf:
                return simple_page(
                    "Admin Register",
                    "<div class='err'>Passwords must match and be at least 4 characters.</div><a href='/admin/register'>Back</a>",
                )
            if conn.execute("SELECT 1 FROM admins WHERE admin_id=?", (admin_id,)).fetchone():
                return simple_page(
                    "Admin Register",
                    "<div class='err'>That Admin ID already exists.</div><a href='/admin/register'>Back</a>",
                )

            conn.execute(
                "INSERT INTO admins (admin_id, full_name, password_hash, email, phone) VALUES (?,?,?,?,?)",
                (admin_id, full_name, generate_password_hash(pw), email, phone),
            )
            conn.commit()
            return redirect(url_for("admin_login", msg="Administrator account created. Please sign in."))
    finally:
        conn.close()

    msg = request.args.get("msg", "")
    mh = f"<div class='ok'>{escape(msg)}</div>" if msg else ""
    body = f"{mh}<h2>Register Administrator ({admin_count} / {MAX_ADMINS} Used)</h2>"
    if admin_count >= MAX_ADMINS:
        body += (
            f"<div class='err'>Only <b>{MAX_ADMINS}</b> administrators are permitted in the system. "
            "New administrator registration is now closed.</div>"
            "<a class='btn' style='background:#0f5132;color:#fff' href='/admin/login'>Proceed to Admin Login</a>"
        )
    else:
        body += (
            "<form method='POST'>"
            "<label>Admin ID *</label><input name='admin_id' placeholder='e.g. ADMIN002' required>"
            "<label>Full Name *</label><input name='full_name' required>"
            "<label>Email *</label><input type='email' name='email' required>"
            "<label>Phone Number *</label><input name='phone' required>"
            "<label>Password *</label><input type='password' name='password' required>"
            "<label>Confirm Password *</label><input type='password' name='confirm' required>"
            "<button type='submit'>Register Administrator</button></form>"
            "<p style='text-align:center;margin-top:14px'><a href='/admin/login'>Already registered? Admin Login</a></p>"
        )
    return simple_page("Admin Register", body)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        role = request.form.get("role", "student")
        uid = request.form.get("user_id", "").strip()
        pw = request.form.get("password", "")
        conn = db()
        try:
            if role == "student":
                row = conn.execute("SELECT * FROM students WHERE adm_no=?", (uid,)).fetchone()
                if row and row["password_hash"] and check_password_hash(row["password_hash"], pw):
                    session.clear()
                    session["user_id"] = row["adm_no"]
                    session["role"] = "student"
                    session["name"] = row["full_name"]
                    return redirect(url_for("dashboard"))
                return simple_page(
                    "Login",
                    "<div class='err'>Invalid Admission Number or password.</div><a href='/login'>Try Again</a>",
                )
            else:
                if uid.upper().startswith("ADMIN"):
                    return simple_page(
                        "Login",
                        "<div class='err'>Admin accounts must use the Admin Login page.</div><a href='/admin/login'>Go to Admin Login</a>",
                    )
                row = conn.execute("SELECT * FROM staff WHERE service_no=?", (uid,)).fetchone()
                if row and row["password_hash"] and check_password_hash(row["password_hash"], pw):
                    session.clear()
                    session["user_id"] = row["service_no"]
                    session["role"] = "staff"
                    session["name"] = row["full_name"]
                    session["staff_role"] = row["role"] or ""
                    return redirect(url_for("dashboard"))
                return simple_page(
                    "Login",
                    "<div class='err'>Invalid Service Number or password.</div><a href='/login'>Try Again</a>",
                )
        finally:
            conn.close()

    msg = request.args.get("msg", "")
    mh = f"<div class='ok'>{escape(msg)}</div>" if msg else ""
    html = head("Login") + f"<div class='box'>{mh}<h2>Student &amp; Staff Login</h2><form method='POST'>"
    html += "<label>Sign in as</label><select name='role'><option value='student'>Student (Admission No)</option><option value='staff'>Lecturer / Staff (Service No)</option></select>"
    html += "<label>Admission / Service Number</label><input name='user_id' required>"
    html += "<label>Password</label><input type='password' name='password' required>"
    html += "<button type='submit'>Sign In</button></form>"
    html += "<p style='text-align:center;margin-top:14px'><a href='/forgot'>Forgot password?</a> &middot; <a href='/register'>Need an account?</a></p>"
    html += "</div>"
    return html + foot()


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        admin_id = request.form.get("admin_id", "").strip()
        pw = request.form.get("password", "")
        conn = db()
        try:
            row = conn.execute("SELECT * FROM admins WHERE admin_id=?", (admin_id,)).fetchone()
            if row and row["password_hash"] and check_password_hash(row["password_hash"], pw):
                session.clear()
                session["user_id"] = row["admin_id"]
                session["role"] = "admin"
                session["name"] = row["full_name"]
                return redirect(url_for("dashboard"))
            return simple_page(
                "Admin Login",
                "<div class='err'>Invalid Admin ID or password.</div><a href='/admin/login'>Try Again</a>",
            )
        finally:
            conn.close()

    msg = request.args.get("msg", "")
    mh = f"<div class='ok'>{escape(msg)}</div>" if msg else ""
    admin_slots = get_admin_count()
    html = head("Admin Login") + f"<div class='box'>{mh}<h2>Administrator Login</h2><form method='POST'>"
    html += "<label>Admin ID</label><input name='admin_id' value='ADMIN001' required>"
    html += "<label>Password</label><input type='password' name='password' required>"
    html += "<button type='submit'>Sign In to Admin</button></form>"
    html += f"<p style='font-size:12px;color:#6b7280;margin-top:12px'>Administrators registered: <b>{admin_slots} / {MAX_ADMINS}</b> &middot; <a href='/admin/register'>Admin Register</a></p>"
    html += "</div>"
    return html + foot()


@app.route("/supervisor/login", methods=["GET", "POST"])
def supervisor_login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        pw = request.form.get("password", "")
        name = request.form.get("supervisor_name", "").strip() or "Host Supervisor"
        company = request.form.get("company_name", "").strip() or "Host Organization"
        conn = db()
        try:
            row = conn.execute("SELECT * FROM supervisors WHERE lower(company_email)=?", (email,)).fetchone()
            if row:
                if not row["password_hash"] or check_password_hash(row["password_hash"], pw):
                    session.clear()
                    session["user_id"] = row["company_email"]
                    session["role"] = "supervisor"
                    session["name"] = row["supervisor_name"] or name
                    session["company_name"] = row["company_name"] or company
                    return redirect(url_for("supervisor_dashboard"))
                return simple_page(
                    "Host Login",
                    "<div class='err'>Incorrect password for this host supervisor account.</div><a href='/supervisor/login'>Try Again</a>",
                )
            if email and len(pw) >= 4:
                conn.execute(
                    """
                    INSERT INTO supervisors (supervisor_name, company_name, company_email, supervisor_phone, supervisor_position, password_hash)
                    VALUES (?,?,?,?,?,?)
                    """,
                    (name, company, email, "", "Host Supervisor", generate_password_hash(pw)),
                )
                conn.commit()
                session.clear()
                session["user_id"] = email
                session["role"] = "supervisor"
                session["name"] = name
                session["company_name"] = company
                return redirect(url_for("supervisor_dashboard"))
            return simple_page(
                "Host Login",
                "<div class='err'>Enter a valid email and a password of at least 4 characters.</div><a href='/supervisor/login'>Try Again</a>",
            )
        finally:
            conn.close()

    html = head("Host Supervisor Login") + "<div class='box'><h2>Host Supervisor Portal Login</h2><form method='POST'>"
    html += "<label>Supervisor Name</label><input name='supervisor_name' placeholder='e.g. Jane Mwangi'>"
    html += "<label>Host Company / Organization</label><input name='company_name' placeholder='e.g. Muranga County ICT'>"
    html += "<label>Supervisor Email *</label><input type='email' name='email' required>"
    html += "<label>Password (min 4 chars) *</label><input type='password' name='password' required>"
    html += "<button type='submit'>Continue to Host Portal</button></form></div>"
    return html + foot()


@app.route("/forgot", methods=["GET", "POST"])
def forgot():
    if request.method == "POST":
        role = request.form.get("role", "student")
        uid = request.form.get("user_id", "").strip()
        conn = db()
        try:
            if role == "student":
                row = conn.execute("SELECT * FROM students WHERE adm_no=?", (uid,)).fetchone()
                if not row or (row["email"] or "").lower() != request.form.get("email", "").strip().lower():
                    return simple_page(
                        "Forgot Password",
                        "<div class='err'>Student record or email did not match.</div><a href='/forgot'>Back</a>",
                    )
            else:
                row = conn.execute("SELECT * FROM staff WHERE service_no=?", (uid,)).fetchone()
                if not row:
                    return simple_page(
                        "Forgot Password",
                        "<div class='err'>Staff record not found.</div><a href='/forgot'>Back</a>",
                    )
            session["reset_user"] = uid
            session["reset_role"] = role
            session["reset_name"] = row["full_name"]
            return redirect(url_for("reset"))
        finally:
            conn.close()

    html = head("Forgot Password") + "<div class='box'><h2>Reset Password</h2><form method='POST'>"
    html += "<label>Account Type</label><select name='role'><option value='student'>Student</option><option value='staff'>Lecturer / Staff</option></select>"
    html += "<label>Admission / Service Number *</label><input name='user_id' required>"
    html += "<label>Registered Email (Students)</label><input type='email' name='email'>"
    html += "<button type='submit'>Verify Account</button></form></div>"
    return html + foot()


@app.route("/reset", methods=["GET", "POST"])
def reset():
    uid = session.get("reset_user")
    role = session.get("reset_role")
    name = session.get("reset_name") or uid
    if not uid or not role:
        return redirect(url_for("forgot"))

    if request.method == "POST":
        pw = request.form.get("password", "")
        conf = request.form.get("confirm", "")
        if len(pw) < 4 or pw != conf:
            return simple_page(
                "Reset Password",
                "<div class='err'>Passwords must match and be at least 4 characters.</div><a href='/reset'>Back</a>",
            )
        conn = db()
        try:
            if role == "student":
                conn.execute("UPDATE students SET password_hash=? WHERE adm_no=?", (generate_password_hash(pw), uid))
            else:
                conn.execute("UPDATE staff SET password_hash=? WHERE service_no=?", (generate_password_hash(pw), uid))
            conn.commit()
        finally:
            conn.close()
        session.pop("reset_user", None)
        session.pop("reset_role", None)
        session.pop("reset_name", None)
        return redirect(url_for("login", msg="Password updated. Please sign in."))

    form_html = (
        f"<h2>Reset Password for {escape(name)}</h2>"
        "<form method='POST'>"
        "<label>New Password *</label><input type='password' name='password' required>"
        "<label>Confirm Password *</label><input type='password' name='confirm' required>"
        "<button type='submit'>Update Password</button>"
        "</form>"
    )
    return simple_page("Reset Password", form_html)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/dashboard")
def dashboard():
    if not logged_in():
        return redirect(url_for("login"))

    role = session.get("role")
    uid = session.get("user_id")
    conn = db()
    try:
        notices = conn.execute("SELECT * FROM notifications ORDER BY id DESC LIMIT 10").fetchall()
    finally:
        conn.close()

    html = head("Dashboard") + "<div class='container'>"
    html += render_welcome_and_roles()

    if role == "admin":
        admin_row = get_admin_profile(uid)
        html += render_admin_details_card(admin_row)
        html += render_all_portals_switcher("management")
    elif role == "student":
        student, logs, total, verified, pending = get_student_stats(uid)
        lecturers = get_student_lecturers(uid)
        html += (
            "<div class='hero'><h2>Welcome, "
            f"{escape(student['full_name'] if student else session.get('name', 'Student'))}</h2>"
            "<p>Track your attachment logs, skills &amp; challenges, attendance, final report, and certificates.</p>"
            "<a href='/portal' class='btn' style='background:#ffc107;color:#0f5132'>Open Attachment Portal</a>"
            "<a href='/downloads' class='btn' style='background:#fff;color:#0f5132'>Letters &amp; Certificates</a></div>"
        )
        html += (
            "<div class='statgrid'>"
            f"<div class='stat'><b>{total} hrs</b>Total Logged</div>"
            f"<div class='stat'><b>{verified} hrs</b>Approved Hours</div>"
            f"<div class='stat'><b>{pending} hrs</b>Pending Review</div>"
            f"<div class='stat'><b>{max(0, 480 - verified)} hrs</b>Remaining to 480h</div>"
            "</div>"
        )
        html += render_lecturer_assignments_card(lecturers, "Your Assigned Lecturers / Assessors")
    elif role == "supervisor":
        return redirect(url_for("supervisor_dashboard"))
    else:
        conn = db()
        try:
            assigned = conn.execute(
                "SELECT * FROM assignments WHERE staff_id=? ORDER BY assigned_at DESC, id DESC",
                (uid,),
            ).fetchall()
        finally:
            conn.close()
        html += (
            "<div class='hero'><h2>Lecturer / Assessor Dashboard</h2>"
            f"<p>Signed in as {escape(session.get('name', uid))} ({escape(uid)})</p>"
            "<a href='/portal' class='btn' style='background:#ffc107;color:#0f5132'>Open Assessor Workspace</a></div>"
        )
        html += "<div class='card'><h3>My Assigned Students</h3>"
        if not assigned:
            html += "<p>No students are assigned to your account yet.</p>"
        else:
            html += "<table><thead><tr><th>Adm No</th><th>Student Name</th><th>Assigned Date</th></tr></thead><tbody>"
            for a in assigned:
                html += f"<tr><td>{escape(a['adm_no'])}</td><td><b>{escape(a['student_name'])}</b></td><td>{escape(a['assigned_at'] or '-')}</td></tr>"
            html += "</tbody></table>"
        html += "</div>"

    html += "<div class='card'><h3>College Notices &amp; Announcements</h3>"
    if not notices:
        html += "<p>No notices posted yet.</p>"
    else:
        for n in notices:
            html += (
                f"<div style='padding:10px 0;border-bottom:1px solid #e5e7eb'>"
                f"<b>{escape(n['title'])}</b> <small style='color:#6b7280'>({escape(n['created_at'] or '')})</small>"
                f"<p style='margin:4px 0 0 0'>{escape(n['body'])}</p></div>"
            )
    html += "</div></div>"
    return html + foot()


@app.route("/intro-letter/download/<int:letter_id>")
def intro_letter_download(letter_id: int):
    if not logged_in():
        return redirect(url_for("login"))
    role = session.get("role")
    uid = session.get("user_id")
    conn = db()
    try:
        row = conn.execute("SELECT * FROM introduction_letters WHERE id=?", (letter_id,)).fetchone()
    finally:
        conn.close()

    if not row:
        return simple_page("Not Found", "<div class='err'>Introduction letter not found.</div><a href='/portal'>Back</a>")

    if role == "student" and row["adm_no"] not in ("ALL", uid):
        return simple_page("Access Denied", "<div class='err'>This letter is not assigned to your account.</div><a href='/portal'>Back</a>")

    file_path = os.path.join(UP, row["filename"])
    if not os.path.exists(file_path):
        return simple_page("File Missing", "<div class='err'>Uploaded letter file is missing on disk.</div><a href='/portal'>Back</a>")

    return send_file(file_path, as_attachment=True, download_name=row["original_name"] or row["filename"])


@app.route("/document/download/<int:doc_id>")
def document_download(doc_id: int):
    if not logged_in():
        return redirect(url_for("login"))
    role = session.get("role")
    uid = session.get("user_id")
    conn = db()
    try:
        row = conn.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone()
    finally:
        conn.close()
    if not row:
        return simple_page("Not Found", "<div class='err'>Document not found.</div><a href='/portal'>Back</a>")
    if role == "student" and row["adm_no"] != uid:
        return simple_page("Access Denied", "<div class='err'>Not authorized to download this document.</div><a href='/portal'>Back</a>")
    file_path = os.path.join(UP, row["filename"])
    if not os.path.exists(file_path):
        return simple_page("File Missing", "<div class='err'>File is missing on disk.</div><a href='/portal'>Back</a>")
    return send_file(file_path, as_attachment=True, download_name=row["original_name"] or row["filename"])


@app.route("/final-report/download/<int:report_id>")
def final_report_download(report_id: int):
    if not logged_in():
        return redirect(url_for("login"))
    role = session.get("role")
    uid = session.get("user_id")
    conn = db()
    try:
        row = conn.execute("SELECT * FROM student_final_reports WHERE id=?", (report_id,)).fetchone()
    finally:
        conn.close()
    if not row or not row["report_filename"]:
        return simple_page("Not Found", "<div class='err'>Attached report file not found.</div><a href='/portal'>Back</a>")
    if role == "student" and row["adm_no"] != uid:
        return simple_page("Access Denied", "<div class='err'>Not authorized to download this report.</div><a href='/portal'>Back</a>")
    file_path = os.path.join(UP, row["report_filename"])
    if not os.path.exists(file_path):
        return simple_page("File Missing", "<div class='err'>Report file is missing on disk.</div><a href='/portal'>Back</a>")
    return send_file(file_path, as_attachment=True, download_name=row["report_original_name"] or row["report_filename"])


@app.route("/admin/report/csv")
def admin_report_csv():
    if not logged_in() or not is_admin():
        return redirect(url_for("admin_login"))
    conn = db()
    try:
        rows = conn.execute(
            """
            SELECT s.adm_no, s.full_name, s.department, s.exam_body, s.host_company,
                   s.phone, s.email,
                   COALESCE(v.status, 'Pending') AS verification_status,
                   COALESCE(c.clearance_status, 'In Progress') AS clearance_status,
                   COALESCE((SELECT SUM(hours) FROM logs l WHERE l.adm_no = s.adm_no), 0) AS total_hours,
                   COALESCE((SELECT SUM(hours) FROM logs l WHERE l.adm_no = s.adm_no AND l.status = 'Approved'), 0) AS approved_hours,
                   COALESCE((SELECT COUNT(*) FROM student_attendance sa WHERE sa.adm_no = s.adm_no AND sa.status = 'Present'), 0) AS present_days,
                   COALESCE((SELECT GROUP_CONCAT(staff_name || ' (' || staff_id || ')', '; ') FROM assignments a WHERE a.adm_no = s.adm_no), '') AS assigned_lecturers
            FROM students s
            LEFT JOIN student_verifications v ON s.adm_no = v.adm_no
            LEFT JOIN student_clearance c ON s.adm_no = c.adm_no
            ORDER BY s.adm_no
            """
        ).fetchall()
    finally:
        conn.close()

    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Adm No",
            "Full Name",
            "Department",
            "Exam Body",
            "Host Company",
            "Phone",
            "Email",
            "Verification Status",
            "Clearance Status",
            "Total Hours",
            "Approved Hours",
            "Present Days",
            "Assigned School Supervisors / Lecturers",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r["adm_no"],
                r["full_name"],
                r["department"],
                r["exam_body"],
                r["host_company"],
                r["phone"],
                r["email"],
                r["verification_status"],
                r["clearance_status"],
                r["total_hours"],
                r["approved_hours"],
                r["present_days"],
                r["assigned_lecturers"],
            ]
        )
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="KTCM_Attachment_Report_{datetime.now().strftime("%Y%m%d")}.csv"'
        },
    )


@app.route("/portal", methods=["GET", "POST"])
def portal():
    if not logged_in():
        return redirect(url_for("login"))

    role = session.get("role")
    uid = session.get("user_id")
    view = request.args.get("view", "").strip()
    dept_filter = request.args.get("dept", "ALL").strip() or "ALL"

    if role == "admin" and not view:
        view = "management"
    elif role == "student":
        view = "student"
    elif role == "staff":
        view = "staff"
    elif role == "supervisor":
        return redirect(url_for("supervisor_dashboard"))

    msg_ok = ""
    msg_err = ""

    if request.method == "POST":
        action = request.form.get("action", "")
        conn = db()
        try:
            if action == "admin_register_attachee" and role == "admin":
                adm_no = request.form.get("adm_no", "").strip()
                full_name = request.form.get("full_name", "").strip()
                dept = request.form.get("department", COURSES[0]).strip()
                exam_body = request.form.get("exam_body", EXAM[0]).strip()
                host_comp = request.form.get("host_company", "").strip() or "Not Assigned Yet"
                email = request.form.get("email", "").strip()
                phone = request.form.get("phone", "").strip()
                pw = request.form.get("password", "").strip() or "1234"
                if not adm_no or not full_name:
                    msg_err = "Admission Number and Full Name are required to register an attachee."
                elif conn.execute("SELECT 1 FROM students WHERE adm_no=?", (adm_no,)).fetchone():
                    msg_err = f"Attachee {adm_no} is already registered."
                else:
                    conn.execute(
                        """
                        INSERT INTO students (adm_no, full_name, department, exam_body, host_company, password_hash, email, phone)
                        VALUES (?,?,?,?,?,?,?,?)
                        """,
                        (adm_no, full_name, dept, exam_body, host_comp, generate_password_hash(pw), email, phone),
                    )
                    conn.execute(
                        "INSERT OR IGNORE INTO student_verifications (adm_no, status, verified_by, verified_at, notes) VALUES (?,'Pending','','','')",
                        (adm_no,),
                    )
                    conn.execute(
                        "INSERT OR IGNORE INTO student_clearance (adm_no, clearance_status, cleared_by, cleared_at, clearance_notes) VALUES (?,'In Progress','','','')",
                        (adm_no,),
                    )
                    conn.commit()
                    msg_ok = f"Attachee {full_name} ({adm_no}) registered."

            elif action == "admin_update_attachee" and role == "admin":
                adm_no = request.form.get("adm_no", "").strip()
                full_name = request.form.get("full_name", "").strip()
                dept = request.form.get("department", COURSES[0]).strip()
                exam_body = request.form.get("exam_body", EXAM[0]).strip()
                host_comp = request.form.get("host_company", "").strip() or "Not Assigned Yet"
                email = request.form.get("email", "").strip()
                phone = request.form.get("phone", "").strip()
                if adm_no and full_name:
                    conn.execute(
                        """
                        UPDATE students
                        SET full_name=?, department=?, exam_body=?, host_company=?, email=?, phone=?
                        WHERE adm_no=?
                        """,
                        (full_name, dept, exam_body, host_comp, email, phone, adm_no),
                    )
                    conn.commit()
                    msg_ok = f"Updated attachee {adm_no}."
                else:
                    msg_err = "Admission Number and Full Name are required."

            elif action == "admin_register_host" and role == "admin":
                sup_name = request.form.get("supervisor_name", "").strip()
                comp_name = request.form.get("company_name", "").strip()
                comp_email = request.form.get("company_email", "").strip().lower()
                sup_phone = request.form.get("supervisor_phone", "").strip()
                sup_pos = request.form.get("supervisor_position", "").strip() or "Host Supervisor"
                pw = request.form.get("password", "").strip() or "1234"
                if not comp_name or not comp_email:
                    msg_err = "Host Company Name and Supervisor Email are required."
                else:
                    existing = conn.execute("SELECT id FROM supervisors WHERE lower(company_email)=?", (comp_email,)).fetchone()
                    if existing:
                        conn.execute(
                            """
                            UPDATE supervisors
                            SET supervisor_name=?, company_name=?, supervisor_phone=?, supervisor_position=?, password_hash=?
                            WHERE id=?
                            """,
                            (sup_name or "Host Supervisor", comp_name, sup_phone, sup_pos, generate_password_hash(pw), existing["id"]),
                        )
                        msg_ok = f"Updated host company/supervisor for {comp_name} ({comp_email})."
                    else:
                        conn.execute(
                            """
                            INSERT INTO supervisors (supervisor_name, company_name, company_email, supervisor_phone, supervisor_position, password_hash)
                            VALUES (?,?,?,?,?,?)
                            """,
                            (sup_name or "Host Supervisor", comp_name, comp_email, sup_phone, sup_pos, generate_password_hash(pw)),
                        )
                        msg_ok = f"Registered host company {comp_name} ({comp_email})."
                    conn.commit()

            elif action == "admin_assign_company" and role == "admin":
                adm_no = request.form.get("adm_no", "").strip()
                host_comp = request.form.get("host_company", "").strip()
                sup_id = request.form.get("supervisor_id", "").strip()
                st_row = conn.execute("SELECT full_name FROM students WHERE adm_no=?", (adm_no,)).fetchone()
                if not st_row:
                    msg_err = "Select a valid student."
                else:
                    sup_row = (
                        conn.execute("SELECT * FROM supervisors WHERE id=?", (sup_id,)).fetchone()
                        if sup_id
                        else None
                    )
                    final_comp = host_comp or (sup_row["company_name"] if sup_row else "")
                    if not final_comp:
                        msg_err = "Select a host company or supervisor."
                    else:
                        conn.execute("UPDATE students SET host_company=? WHERE adm_no=?", (final_comp, adm_no))
                        if sup_row:
                            prof_exists = conn.execute("SELECT 1 FROM student_profile WHERE adm_no=?", (adm_no,)).fetchone()
                            if prof_exists:
                                conn.execute(
                                    "UPDATE student_profile SET sup_name=?, sup_title=?, sup_phone=?, sup_email=? WHERE adm_no=?",
                                    (sup_row["supervisor_name"], sup_row["supervisor_position"], sup_row["supervisor_phone"], sup_row["company_email"], adm_no),
                                )
                            else:
                                conn.execute(
                                    """
                                    INSERT INTO student_profile (adm_no, sup_name, sup_title, sup_phone, sup_email)
                                    VALUES (?,?,?,?,?)
                                    """,
                                    (adm_no, sup_row["supervisor_name"], sup_row["supervisor_position"], sup_row["supervisor_phone"], sup_row["company_email"]),
                                )
                        conn.commit()
                        msg_ok = f"Assigned {st_row['full_name']} ({adm_no}) to host company '{final_comp}'."

            elif action == "admin_reset_password" and role == "admin":
                acct_type = request.form.get("acct_type", "student")
                target_id = request.form.get("target_id", "").strip()
                new_pw = request.form.get("new_password", "").strip()
                if len(new_pw) < 4:
                    msg_err = "New password must be at least 4 characters."
                elif acct_type == "student" and conn.execute("SELECT 1 FROM students WHERE adm_no=?", (target_id,)).fetchone():
                    conn.execute("UPDATE students SET password_hash=? WHERE adm_no=?", (generate_password_hash(new_pw), target_id))
                    conn.commit()
                    msg_ok = f"Password reset for student {target_id}."
                elif acct_type == "staff" and conn.execute("SELECT 1 FROM staff WHERE service_no=?", (target_id,)).fetchone():
                    conn.execute("UPDATE staff SET password_hash=? WHERE service_no=?", (generate_password_hash(new_pw), target_id))
                    conn.commit()
                    msg_ok = f"Password reset for staff {target_id}."
                else:
                    msg_err = "Account not found for password reset."

            elif action == "admin_delete_account" and role == "admin":
                acct_type = request.form.get("acct_type", "student")
                target_id = request.form.get("target_id", "").strip()
                if acct_type == "student":
                    conn.execute("DELETE FROM students WHERE adm_no=?", (target_id,))
                    conn.execute("DELETE FROM student_verifications WHERE adm_no=?", (target_id,))
                    conn.execute("DELETE FROM student_clearance WHERE adm_no=?", (target_id,))
                    conn.execute("DELETE FROM assignments WHERE adm_no=?", (target_id,))
                    conn.commit()
                    msg_ok = f"Removed student account {target_id}."
                elif acct_type == "staff":
                    conn.execute("DELETE FROM staff WHERE service_no=?", (target_id,))
                    conn.execute("DELETE FROM assignments WHERE staff_id=?", (target_id,))
                    conn.commit()
                    msg_ok = f"Removed staff account {target_id}."

            elif action == "admin_delete_doc" and role == "admin":
                doc_id = request.form.get("doc_id", "").strip()
                doc_row = conn.execute("SELECT filename FROM documents WHERE id=?", (doc_id,)).fetchone()
                if doc_row:
                    fpath = os.path.join(UP, doc_row["filename"])
                    if os.path.exists(fpath):
                        try:
                            os.remove(fpath)
                        except OSError:
                            pass
                    conn.execute("DELETE FROM documents WHERE id=?", (doc_id,))
                    conn.commit()
                    msg_ok = f"Deleted attachment document #{doc_id}."

            elif action == "admin_clearance" and role == "admin":
                target_adm = request.form.get("adm_no", "").strip()
                c_status = request.form.get("clearance_status", "Cleared").strip()
                c_notes = request.form.get("clearance_notes", "").strip()
                if c_status not in ("Cleared", "Pending Clearance", "In Progress"):
                    c_status = "Pending Clearance"
                if conn.execute("SELECT 1 FROM students WHERE adm_no=?", (target_adm,)).fetchone():
                    conn.execute(
                        """
                        INSERT INTO student_clearance (adm_no, clearance_status, cleared_by, cleared_at, clearance_notes)
                        VALUES (?,?,?,?,?)
                        ON CONFLICT(adm_no) DO UPDATE SET
                            clearance_status=excluded.clearance_status,
                            cleared_by=excluded.cleared_by,
                            cleared_at=excluded.cleared_at,
                            clearance_notes=excluded.clearance_notes
                        """,
                        (
                            target_adm,
                            c_status,
                            session.get("name", uid),
                            datetime.now().strftime("%Y-%m-%d %H:%M"),
                            c_notes,
                        ),
                    )
                    conn.commit()
                    msg_ok = f"Completion & clearance status for {target_adm} set to {c_status}."
                else:
                    msg_err = "Student record not found."

            elif action == "add_log" and (role == "student" or role == "admin"):
                target_adm = request.form.get("adm_no", uid).strip() if role == "admin" else uid
                log_date = request.form.get("log_date", "").strip()
                competency = request.form.get("competency", "General Duties").strip()
                desc = request.form.get("task_description", "").strip()
                try:
                    hours = int(request.form.get("hours", "0"))
                except ValueError:
                    hours = 0
                if not log_date or not desc or hours <= 0:
                    msg_err = "Please enter a valid date, task description, and positive hours."
                else:
                    conn.execute(
                        """
                        INSERT INTO logs (adm_no, log_date, competency, task_description, hours, status)
                        VALUES (?,?,?,?,?,'Pending')
                        """,
                        (target_adm, log_date, competency, desc, hours),
                    )
                    conn.commit()
                    msg_ok = "Daily log entry submitted."

            elif action == "save_profile" and (role == "student" or role == "admin"):
                target_adm = request.form.get("adm_no", uid).strip() if role == "admin" else uid
                st_full_name = request.form.get("full_name", "").strip()
                st_phone = request.form.get("phone", "").strip()
                st_email = request.form.get("email", "").strip()
                host_company = request.form.get("host_company", "").strip() or "Not Assigned Yet"
                if st_full_name:
                    conn.execute(
                        "UPDATE students SET full_name=?, phone=?, email=?, host_company=? WHERE adm_no=?",
                        (st_full_name, st_phone, st_email, host_company, target_adm),
                    )
                else:
                    conn.execute("UPDATE students SET host_company=? WHERE adm_no=?", (host_company, target_adm))
                existing = conn.execute("SELECT 1 FROM student_profile WHERE adm_no=?", (target_adm,)).fetchone()
                vals = (
                    request.form.get("id_number", "").strip(),
                    request.form.get("year_semester", "").strip(),
                    request.form.get("next_kin", "").strip(),
                    request.form.get("next_phone", "").strip(),
                    request.form.get("host_county", "").strip(),
                    request.form.get("host_town", "").strip(),
                    request.form.get("host_building", "").strip(),
                    request.form.get("host_dept", "").strip(),
                    request.form.get("sup_name", "").strip(),
                    request.form.get("sup_title", "").strip(),
                    request.form.get("sup_phone", "").strip(),
                    request.form.get("sup_email", "").strip(),
                    request.form.get("insurance", "").strip(),
                    request.form.get("start_date", "").strip(),
                    request.form.get("end_date", "").strip(),
                    request.form.get("county", "").strip(),
                )
                if existing:
                    conn.execute(
                        """
                        UPDATE student_profile SET
                            id_number=?, year_semester=?, next_kin=?, next_phone=?,
                            host_county=?, host_town=?, host_building=?, host_dept=?,
                            sup_name=?, sup_title=?, sup_phone=?, sup_email=?,
                            insurance=?, start_date=?, end_date=?, county=?
                        WHERE adm_no=?
                        """,
                        vals + (target_adm,),
                    )
                else:
                    conn.execute(
                        """
                        INSERT INTO student_profile (
                            id_number, year_semester, next_kin, next_phone,
                            host_county, host_town, host_building, host_dept,
                            sup_name, sup_title, sup_phone, sup_email,
                            insurance, start_date, end_date, county, adm_no
                        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                        """,
                        vals + (target_adm,),
                    )
                conn.commit()
                msg_ok = "Personal and attachment profile details updated."

            elif action == "save_skills_challenges" and (role == "student" or role == "admin"):
                target_adm = request.form.get("adm_no", uid).strip() if role == "admin" else uid
                entry_date = request.form.get("entry_date", "").strip() or datetime.now().strftime("%Y-%m-%d")
                skills = request.form.get("skills_acquired", "").strip()
                challenges = request.form.get("challenges_encountered", "").strip()
                resolved = request.form.get("how_resolved", "").strip()
                if not skills and not challenges:
                    msg_err = "Please enter skills acquired or challenges encountered."
                else:
                    conn.execute(
                        """
                        INSERT INTO student_skills_challenges (adm_no, entry_date, skills_acquired, challenges_encountered, how_resolved, created_at)
                        VALUES (?,?,?,?,?,?)
                        """,
                        (target_adm, entry_date, skills, challenges, resolved, datetime.now().strftime("%Y-%m-%d %H:%M")),
                    )
                    conn.commit()
                    msg_ok = "Skills acquired and challenges encountered recorded."

            elif action == "submit_final_report" and (role == "student" or role == "admin"):
                target_adm = request.form.get("adm_no", uid).strip() if role == "admin" else uid
                r_title = request.form.get("report_title", "").strip() or "Final Industrial Attachment Report"
                exec_sum = request.form.get("executive_summary", "").strip()
                key_lrn = request.form.get("key_learnings", "").strip()
                recs = request.form.get("recommendations", "").strip()
                r_status = request.form.get("status", "Submitted").strip()
                if r_status not in ("Draft", "Submitted"):
                    r_status = "Submitted"
                f = request.files.get("report_file")
                safe_name = ""
                orig_name = ""
                if f and f.filename:
                    if allowed(f.filename):
                        safe_name = f"REPORT_{target_adm}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{secure_filename(f.filename)}"
                        f.save(os.path.join(UP, safe_name))
                        orig_name = f.filename
                    else:
                        msg_err = "Invalid report file format (allowed: pdf, png, jpg, jpeg, doc, docx)."
                if not msg_err:
                    if not exec_sum and not safe_name:
                        msg_err = "Please provide an executive summary or attach a report file."
                    else:
                        conn.execute(
                            """
                            INSERT INTO student_final_reports (
                                adm_no, report_title, executive_summary, key_learnings,
                                recommendations, report_filename, report_original_name, status, submitted_at
                            ) VALUES (?,?,?,?,?,?,?,?,?)
                            """,
                            (
                                target_adm,
                                r_title,
                                exec_sum,
                                key_lrn,
                                recs,
                                safe_name,
                                orig_name,
                                r_status,
                                datetime.now().strftime("%Y-%m-%d %H:%M"),
                            ),
                        )
                        conn.commit()
                        msg_ok = f"Final attachment report '{r_title}' saved ({r_status})."

            elif action == "respond_supervisor" and (role == "student" or role == "admin"):
                target_adm = request.form.get("adm_no", uid).strip() if role == "admin" else uid
                ref_note = request.form.get("reference_note", "").strip() or "Supervisor Comment / Correction"
                resp_text = request.form.get("response_text", "").strip()
                corr_act = request.form.get("correction_action", "").strip()
                if not resp_text:
                    msg_err = "Please enter your response to the supervisor's comment or correction."
                else:
                    conn.execute(
                        """
                        INSERT INTO student_supervisor_responses (adm_no, reference_note, response_text, correction_action, responded_at)
                        VALUES (?,?,?,?,?)
                        """,
                        (target_adm, ref_note, resp_text, corr_act, datetime.now().strftime("%Y-%m-%d %H:%M")),
                    )
                    conn.commit()
                    msg_ok = "Response and correction note submitted."

            elif action == "log_attendance" and (role == "student" or role == "admin"):
                target_adm = request.form.get("adm_no", uid).strip() if role == "admin" else uid
                att_date = request.form.get("att_date", "").strip() or datetime.now().strftime("%Y-%m-%d")
                att_status = request.form.get("att_status", "Present").strip()
                if att_status not in ("Present", "Late", "Excused", "Absent"):
                    att_status = "Present"
                t_in = request.form.get("time_in", "").strip()
                t_out = request.form.get("time_out", "").strip()
                att_notes = request.form.get("notes", "").strip()
                conn.execute(
                    """
                    INSERT INTO student_attendance (adm_no, att_date, status, time_in, time_out, notes)
                    VALUES (?,?,?,?,?,?)
                    """,
                    (target_adm, att_date, att_status, t_in, t_out, att_notes),
                )
                conn.commit()
                msg_ok = f"Attendance recorded for {att_date} ({att_status})."

            elif action == "save_rules_compliance" and (role == "student" or role == "admin"):
                target_adm = request.form.get("adm_no", uid).strip() if role == "admin" else uid
                agreed = 1 if request.form.get("agreed_rules") == "yes" else 0
                r_notes = request.form.get("rules_notes", "").strip()
                if not agreed:
                    msg_err = "Please check the box confirming you observe company rules and safety guidelines."
                else:
                    conn.execute(
                        """
                        INSERT INTO student_rules_compliance (adm_no, agreed_rules, rules_notes, updated_at)
                        VALUES (?,?,?,?)
                        ON CONFLICT(adm_no) DO UPDATE SET
                            agreed_rules=excluded.agreed_rules,
                            rules_notes=excluded.rules_notes,
                            updated_at=excluded.updated_at
                        """,
                        (target_adm, agreed, r_notes, datetime.now().strftime("%Y-%m-%d %H:%M")),
                    )
                    conn.commit()
                    msg_ok = "Company rules & conduct compliance recorded."

            elif action == "host_feedback" and (role == "student" or role == "admin"):
                target_adm = request.form.get("adm_no", uid).strip() if role == "admin" else uid
                st_row = conn.execute("SELECT full_name, host_company FROM students WHERE adm_no=?", (target_adm,)).fetchone()
                st_name = st_row["full_name"] if st_row else target_adm
                host_comp = request.form.get("host_company", "").strip() or (st_row["host_company"] if st_row else "Host Organization")
                fb_rating = request.form.get("rating", "Good").strip()
                fb_remark = request.form.get("remark", "").strip()
                if not fb_remark:
                    msg_err = "Please enter your remark or feedback about the host."
                else:
                    conn.execute(
                        """
                        INSERT INTO student_host_feedback (adm_no, student_name, host_company, rating, remark, created_at)
                        VALUES (?,?,?,?,?,?)
                        """,
                        (target_adm, st_name, host_comp, fb_rating, fb_remark, datetime.now().strftime("%Y-%m-%d %H:%M")),
                    )
                    conn.commit()
                    msg_ok = "Your feedback/remark about the host has been saved."

            elif action == "upload_intro_letter" and role == "admin":
                target_adm = request.form.get("adm_no", "ALL").strip() or "ALL"
                letter_title = request.form.get("title", "").strip() or "Original Attachment Introduction Letter"
                f = request.files.get("file")
                if not f or not f.filename or not allowed(f.filename):
                    msg_err = "Please choose a valid introduction letter file (pdf, png, jpg, jpeg, doc, docx)."
                else:
                    if target_adm == "ALL":
                        st_name = "All Students"
                    else:
                        st_row = conn.execute("SELECT full_name FROM students WHERE adm_no=?", (target_adm,)).fetchone()
                        st_name = st_row["full_name"] if st_row else target_adm
                    safe_name = f"INTRO_{target_adm}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{secure_filename(f.filename)}"
                    f.save(os.path.join(UP, safe_name))
                    conn.execute(
                        """
                        INSERT INTO introduction_letters (adm_no, student_name, title, filename, original_name, uploaded_by, uploaded_at)
                        VALUES (?,?,?,?,?,?,?)
                        """,
                        (
                            target_adm,
                            st_name,
                            letter_title,
                            safe_name,
                            f.filename,
                            session.get("name", uid),
                            datetime.now().strftime("%Y-%m-%d %H:%M"),
                        ),
                    )
                    conn.commit()
                    msg_ok = f"Introduction letter '{letter_title}' uploaded."

            elif action == "verify_student" and role == "admin":
                target_adm = request.form.get("adm_no", "").strip()
                v_status = request.form.get("verification_status", "Verified").strip()
                v_notes = request.form.get("verification_notes", "").strip()
                if v_status not in ("Verified", "Pending", "Needs Review"):
                    v_status = "Verified"
                if conn.execute("SELECT 1 FROM students WHERE adm_no=?", (target_adm,)).fetchone():
                    conn.execute(
                        """
                        INSERT INTO student_verifications (adm_no, status, verified_by, verified_at, notes)
                        VALUES (?,?,?,?,?)
                        ON CONFLICT(adm_no) DO UPDATE SET
                            status=excluded.status,
                            verified_by=excluded.verified_by,
                            verified_at=excluded.verified_at,
                            notes=excluded.notes
                        """,
                        (
                            target_adm,
                            v_status,
                            session.get("name", uid),
                            datetime.now().strftime("%Y-%m-%d %H:%M"),
                            v_notes,
                        ),
                    )
                    conn.commit()
                    msg_ok = f"Student {target_adm} marked as {v_status}."
                else:
                    msg_err = "Student record not found."

            elif action == "upload_doc" and (role in ("student", "admin")):
                target_adm = request.form.get("adm_no", uid).strip() if role == "admin" else uid
                doc_type = request.form.get("doc_type", "Attachment Document").strip()
                doc_title = request.form.get("doc_title", "").strip() or doc_type
                f = request.files.get("file")
                if not f or not f.filename or not allowed(f.filename):
                    msg_err = "Please upload a valid file (pdf, png, jpg, jpeg, doc, docx)."
                else:
                    st_row = conn.execute("SELECT full_name FROM students WHERE adm_no=?", (target_adm,)).fetchone()
                    st_name = st_row["full_name"] if st_row else target_adm
                    safe_name = f"{target_adm}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{secure_filename(f.filename)}"
                    f.save(os.path.join(UP, safe_name))
                    conn.execute(
                        """
                        INSERT INTO documents (adm_no, student_name, doc_type, doc_title, filename, original_name)
                        VALUES (?,?,?,?,?,?)
                        """,
                        (target_adm, st_name, doc_type, doc_title, safe_name, f.filename),
                    )
                    conn.commit()
                    msg_ok = "Document uploaded."

            elif action == "verify_log" and role in ("staff", "admin"):
                log_id = request.form.get("log_id", "").strip()
                new_status = request.form.get("status", "Approved")
                if new_status not in ("Approved", "Rejected", "Pending"):
                    new_status = "Pending"
                conn.execute(
                    "UPDATE logs SET status=?, verified_at=?, verified_by=? WHERE id=?",
                    (new_status, datetime.now().strftime("%Y-%m-%d %H:%M"), session.get("name", uid), log_id),
                )
                conn.commit()
                msg_ok = f"Log #{log_id} marked as {new_status}."

            elif action == "assign_lecturer" and role == "admin":
                staff_id = request.form.get("staff_id", "").strip()
                adm_no = request.form.get("adm_no", "").strip()
                st = conn.execute("SELECT full_name FROM students WHERE adm_no=?", (adm_no,)).fetchone()
                sf = conn.execute("SELECT full_name FROM staff WHERE service_no=?", (staff_id,)).fetchone()
                if not st or not sf:
                    msg_err = "Select both a valid student and a valid lecturer/staff member."
                else:
                    exists = conn.execute(
                        "SELECT 1 FROM assignments WHERE staff_id=? AND adm_no=?", (staff_id, adm_no)
                    ).fetchone()
                    if exists:
                        msg_err = "This lecturer is already assigned to that student."
                    else:
                        conn.execute(
                            """
                            INSERT INTO assignments (staff_id, staff_name, adm_no, student_name, assigned_at)
                            VALUES (?,?,?,?,?)
                            """,
                            (
                                staff_id,
                                sf["full_name"],
                                adm_no,
                                st["full_name"],
                                datetime.now().strftime("%Y-%m-%d"),
                            ),
                        )
                        conn.commit()
                        msg_ok = f"Assigned {sf['full_name']} to {st['full_name']} ({adm_no})."

            elif action == "remove_assignment" and role == "admin":
                assign_id = request.form.get("assignment_id", "").strip()
                conn.execute("DELETE FROM assignments WHERE id=?", (assign_id,))
                conn.commit()
                msg_ok = "Lecturer assignment removed."

            elif action == "post_notice" and role == "admin":
                title = request.form.get("title", "").strip()
                body = request.form.get("body", "").strip()
                if title and body:
                    conn.execute(
                        "INSERT INTO notifications (title, body, created_at, is_broadcast) VALUES (?,?,?,1)",
                        (title, body, datetime.now().strftime("%Y-%m-%d %H:%M")),
                    )
                    conn.commit()
                    msg_ok = "Notice published."
                else:
                    msg_err = "Notice title and body are required."

            elif action == "send_msg":
                msg_text = request.form.get("message", "").strip()
                if msg_text:
                    conn.execute(
                        "INSERT INTO messages (from_id, from_name, message, created_at, reply) VALUES (?,?,?,?,?)",
                        (uid, session.get("name", uid), msg_text, datetime.now().strftime("%Y-%m-%d %H:%M"), ""),
                    )
                    conn.commit()
                    msg_ok = "Message sent."

            elif action == "reply_msg" and role == "admin":
                msg_id = request.form.get("msg_id", "").strip()
                reply_text = request.form.get("reply", "").strip()
                conn.execute("UPDATE messages SET reply=? WHERE id=?", (reply_text, msg_id))
                conn.commit()
                msg_ok = "Reply saved."
        finally:
            conn.close()

    html = head("Portal") + "<div class='container'>"
    html += render_welcome_and_roles()
    if msg_ok:
        html += f"<div class='ok'>{escape(msg_ok)}</div>"
    if msg_err:
        html += f"<div class='err'>{escape(msg_err)}</div>"

    conn = db()
    try:
        if role == "admin":
            html += render_admin_details_card(get_admin_profile(uid))
            html += render_all_portals_switcher(view)

        if role == "admin" and view == "management":
            all_students = conn.execute(
                """
                SELECT s.*,
                       COALESCE(v.status, 'Pending') AS ver_status,
                       COALESCE(v.verified_by, '') AS ver_by,
                       COALESCE(v.verified_at, '') AS ver_at,
                       COALESCE(v.notes, '') AS ver_notes,
                       COALESCE(c.clearance_status, 'In Progress') AS clr_status,
                       COALESCE(c.cleared_by, '') AS clr_by,
                       COALESCE(c.cleared_at, '') AS clr_at,
                       COALESCE(c.clearance_notes, '') AS clr_notes,
                       COALESCE(p.id_number, '') AS id_number,
                       COALESCE(p.host_town, '') AS host_town,
                       COALESCE(p.sup_name, '') AS sup_name,
                       COALESCE(p.sup_phone, '') AS sup_phone,
                       COALESCE(p.sup_email, '') AS sup_email,
                       COALESCE((SELECT COALESCE(SUM(hours), 0) FROM logs l WHERE l.adm_no = s.adm_no), 0) AS total_hrs,
                       COALESCE((SELECT COALESCE(SUM(hours), 0) FROM logs l WHERE l.adm_no = s.adm_no AND l.status = 'Approved'), 0) AS approved_hrs
                FROM students s
                LEFT JOIN student_verifications v ON s.adm_no = v.adm_no
                LEFT JOIN student_clearance c ON s.adm_no = c.adm_no
                LEFT JOIN student_profile p ON s.adm_no = p.adm_no
                ORDER BY s.adm_no
                """
            ).fetchall()
            all_staff = conn.execute("SELECT * FROM staff ORDER BY department, service_no").fetchall()
            all_supervisors = conn.execute("SELECT * FROM supervisors ORDER BY company_name, supervisor_name").fetchall()
            all_assignments = conn.execute(
                """
                SELECT a.*, s.department, s.role AS staff_role
                FROM assignments a
                LEFT JOIN staff s ON a.staff_id = s.service_no
                ORDER BY a.staff_name ASC, a.adm_no ASC
                """
            ).fetchall()
            all_docs = conn.execute("SELECT * FROM documents ORDER BY id DESC").fetchall()
            all_logs = conn.execute(
                """
                SELECT l.*, s.full_name AS student_name, s.department
                FROM logs l
                LEFT JOIN students s ON l.adm_no = s.adm_no
                ORDER BY l.id DESC LIMIT 30
                """
            ).fetchall()
            all_messages = conn.execute("SELECT * FROM messages ORDER BY id DESC").fetchall()
            all_feedback = conn.execute("SELECT * FROM student_host_feedback ORDER BY id DESC").fetchall()
            all_letters = conn.execute("SELECT * FROM introduction_letters ORDER BY id DESC").fetchall()

            cleared_cnt = sum(1 for st in all_students if (st["clr_status"] or "") == "Cleared")
            verified_cnt = sum(1 for st in all_students if (st["ver_status"] or "") == "Verified")
            total_logged_all = sum(int(st["total_hrs"] or 0) for st in all_students)
            html += (
                "<div class='card'><h3>Monitor Attachment Activities &amp; Generate Reports</h3>"
                "<div class='statgrid'>"
                f"<div class='stat'><b>{len(all_students)}</b>Registered Attachees</div>"
                f"<div class='stat'><b>{len(all_supervisors)}</b>Host Supervisors</div>"
                f"<div class='stat'><b>{total_logged_all} hrs</b>Total Logged Hours</div>"
                f"<div class='stat'><b>{verified_cnt} / {cleared_cnt}</b>Verified / Cleared</div>"
                "</div>"
                f"<a class='btn' style='background:#0f5132;color:#fff' href='{url_for('admin_report_csv')}'>Download Attachment Activity Report (.CSV)</a>"
                f"<a class='btn' style='background:#ffc107;color:#0f5132' href='{url_for('downloads')}'>Certificates &amp; Summary</a>"
                "</div>"
            )

            html += "<div class='card'><h3>Filter Lecturers &amp; Students by Department</h3>"
            html += "<form method='GET' style='display:flex;gap:12px;flex-wrap:wrap;align-items:flex-end'>"
            html += "<input type='hidden' name='view' value='management'>"
            html += "<div style='flex:1;min-width:240px'><label style='margin-top:0'>Department</label>"
            html += "<select name='dept' onchange='this.form.submit()'>"
            html += f"<option value='ALL'{' selected' if dept_filter=='ALL' else ''}>All Departments</option>"
            for c in COURSES:
                sel = " selected" if dept_filter.lower() == c.lower() else ""
                html += f"<option value='{escape(c)}'{sel}>{escape(c)}</option>"
            html += "</select></div>"
            html += "<button type='submit' class='inline-btn' style='padding:11px 16px'>Apply Filter</button>"
            if dept_filter != "ALL":
                html += "<a class='btn' style='background:#e5e7eb;color:#111827;margin-top:0' href='/portal?view=management'>Reset</a>"
            html += "</form></div>"

            filtered_staff = (
                all_staff
                if dept_filter == "ALL"
                else [sf for sf in all_staff if (sf["department"] or "").strip().lower() == dept_filter.lower()]
            )
            filtered_students = (
                all_students
                if dept_filter == "ALL"
                else [st for st in all_students if (st["department"] or "").strip().lower() == dept_filter.lower()]
            )

            html += "<div class='card'><h3>Register New Attachee</h3>"
            html += "<form method='POST'><input type='hidden' name='action' value='admin_register_attachee'>"
            html += "<div class='grid2'>"
            html += "<div><label>Admission Number *</label><input name='adm_no' placeholder='e.g. KTCM/2026/001' required></div>"
            html += "<div><label>Full Name *</label><input name='full_name' required></div>"
            html += f"<div><label>Course / Department *</label><select name='department'>{opts(COURSES)}</select></div>"
            html += f"<div><label>Exam Body *</label><select name='exam_body'>{opts(EXAM)}</select></div>"
            html += "<div><label>Host Company</label><input name='host_company' placeholder='Optional or assign below'></div>"
            html += "<div><label>Initial Password</label><input name='password' value='1234' required></div>"
            html += "<div><label>Phone</label><input name='phone'></div>"
            html += "<div><label>Email</label><input type='email' name='email'></div>"
            html += "</div><button type='submit'>Register Attachee</button></form></div>"

            html += "<div class='card'><h3>Register Host Company &amp; Supervisor</h3>"
            html += "<form method='POST'><input type='hidden' name='action' value='admin_register_host'>"
            html += "<div class='grid2'>"
            html += "<div><label>Host Company / Organization *</label><input name='company_name' required></div>"
            html += "<div><label>Supervisor Name *</label><input name='supervisor_name' required></div>"
            html += "<div><label>Supervisor Email (Login ID) *</label><input type='email' name='company_email' required></div>"
            html += "<div><label>Supervisor Phone</label><input name='supervisor_phone'></div>"
            html += "<div><label>Supervisor Position</label><input name='supervisor_position' value='Host Supervisor'></div>"
            html += "<div><label>Portal Password</label><input name='password' value='1234' required></div>"
            html += "</div><button type='submit'>Save Host Company &amp; Supervisor</button></form>"
            if all_supervisors:
                html += "<h4 style='margin-top:16px'>Registered Host Companies &amp; Supervisors</h4>"
                html += "<table><thead><tr><th>Company</th><th>Supervisor</th><th>Position</th><th>Email</th><th>Phone</th></tr></thead><tbody>"
                for sp in all_supervisors:
                    html += (
                        f"<tr><td><b>{escape(sp['company_name'] or '-')}</b></td>"
                        f"<td>{escape(sp['supervisor_name'] or '-')}</td>"
                        f"<td>{escape(sp['supervisor_position'] or '-')}</td>"
                        f"<td>{escape(sp['company_email'] or '-')}</td>"
                        f"<td>{escape(sp['supervisor_phone'] or '-')}</td></tr>"
                    )
                html += "</tbody></table>"
            html += "</div>"

            html += "<div class='grid2'>"
            html += "<div class='card'><h3>Assign Student to Host Company &amp; Supervisor</h3>"
            html += "<form method='POST'><input type='hidden' name='action' value='admin_assign_company'>"
            html += (
                "<label>Student *</label><select name='adm_no'>"
                + "".join(
                    f"<option value='{escape(st['adm_no'])}'>{escape(st['full_name'])} ({escape(st['adm_no'])}) - {escape(st['host_company'] or 'No Host')}</option>"
                    for st in all_students
                )
                + "</select>"
            )
            html += (
                "<label>Registered Host Supervisor (Optional)</label><select name='supervisor_id'>"
                "<option value=''>-- Select Registered Supervisor --</option>"
                + "".join(
                    f"<option value='{sp['id']}'>{escape(sp['company_name'])} - {escape(sp['supervisor_name'])} ({escape(sp['company_email'])})</option>"
                    for sp in all_supervisors
                )
                + "</select>"
            )
            html += "<label>Host Company Name (Override or Custom)</label><input name='host_company' placeholder='Leave blank to use selected supervisor company'>"
            html += "<button type='submit'>Assign to Host Company</button></form></div>"

            staff_for_assign = filtered_staff if (dept_filter != "ALL" and filtered_staff) else all_staff
            staff_dept_map = {sf["service_no"]: (sf["department"] or "") for sf in all_staff}
            students_payload = json.dumps(
                [
                    {
                        "adm_no": st["adm_no"],
                        "full_name": st["full_name"],
                        "department": st["department"] or "",
                    }
                    for st in all_students
                ]
            )
            staff_dept_json = json.dumps(staff_dept_map)

            html += "<div class='card'><h3>Assign Student to School Supervisor / Lecturer</h3>"
            html += "<form method='POST'><input type='hidden' name='action' value='assign_lecturer'>"
            html += (
                "<label>School Supervisor / Lecturer</label><select name='staff_id' id='assignStaffSelect' onchange='filterStudentsByStaff()'>"
                + "".join(
                    f"<option value='{escape(sf['service_no'])}'>{escape(sf['full_name'])} ({escape(sf['service_no'])}) - {escape(sf['department'] or 'No Dept')}</option>"
                    for sf in staff_for_assign
                )
                + "</select>"
            )
            html += (
                "<label>Student <span id='deptFilterNote' style='font-weight:400;color:#0f5132'></span></label>"
                "<select name='adm_no' id='assignStudentSelect'></select>"
                "<label style='font-weight:400;font-size:12px;margin-top:6px'>"
                "<input type='checkbox' id='showAllStudentsChk' onchange='filterStudentsByStaff()' style='width:auto;margin-right:6px'>"
                "Show students from all departments</label>"
            )
            html += "<button type='submit'>Assign School Supervisor</button></form>"
            html += f"""
            <script>
            const ALL_STUDENTS = {students_payload};
            const STAFF_DEPTS = {staff_dept_json};
            function filterStudentsByStaff(){{
              const staffSel = document.getElementById('assignStaffSelect');
              const stuSel = document.getElementById('assignStudentSelect');
              const showAll = document.getElementById('showAllStudentsChk').checked;
              const note = document.getElementById('deptFilterNote');
              if(!staffSel || !stuSel) return;
              const dept = (STAFF_DEPTS[staffSel.value] || '').trim();
              let matches = ALL_STUDENTS;
              if(!showAll && dept){{
                matches = ALL_STUDENTS.filter(s => (s.department || '').trim().toLowerCase() === dept.toLowerCase());
                note.textContent = '(Department: ' + dept + ')';
              }} else {{
                note.textContent = dept ? '(All Departments · Staff Dept: ' + dept + ')' : '(All Departments)';
              }}
              stuSel.innerHTML = '';
              if(matches.length === 0){{
                const opt = document.createElement('option');
                opt.value = '';
                opt.textContent = 'No students in ' + (dept || 'this department') + ' yet';
                stuSel.appendChild(opt);
              }} else {{
                matches.forEach(s => {{
                  const opt = document.createElement('option');
                  opt.value = s.adm_no;
                  opt.textContent = s.full_name + ' (' + s.adm_no + ') - ' + (s.department || 'No Course');
                  stuSel.appendChild(opt);
                }});
              }}
            }}
            filterStudentsByStaff();
            </script>
            """
            html += "</div></div>"

            html += "<div class='card'><h3>Upload Original Introduction Letter</h3>"
            html += "<form method='POST' enctype='multipart/form-data'><input type='hidden' name='action' value='upload_intro_letter'>"
            html += "<div class='grid2'>"
            html += (
                "<div><label>Target Student (or All Students)</label><select name='adm_no'>"
                "<option value='ALL'>All Students (General Letter)</option>"
                + "".join(
                    f"<option value='{escape(st['adm_no'])}'>{escape(st['full_name'])} ({escape(st['adm_no'])})</option>"
                    for st in all_students
                )
                + "</select></div>"
            )
            html += "<div><label>Letter Title *</label><input name='title' value='Original Industrial Attachment Introduction Letter' required></div>"
            html += "</div>"
            html += "<label>Introduction Letter File (pdf, png, jpg, jpeg, doc, docx) *</label><input type='file' name='file' required>"
            html += "<button type='submit'>Upload Introduction Letter</button></form>"
            if all_letters:
                html += "<h4 style='margin-top:16px'>Uploaded Introduction Letters</h4>"
                html += "<table><thead><tr><th>Title</th><th>Target</th><th>File</th><th>Uploaded</th><th>Download</th></tr></thead><tbody>"
                for lt in all_letters:
                    tgt = "All Students" if lt["adm_no"] == "ALL" else f"{lt['student_name']} ({lt['adm_no']})"
                    html += (
                        f"<tr><td><b>{escape(lt['title'])}</b></td><td>{escape(tgt)}</td>"
                        f"<td>{escape(lt['original_name'] or lt['filename'])}</td><td>{escape(lt['uploaded_at'] or '-')}</td>"
                        f"<td><a class='btn' style='background:#0f5132;color:#fff' href='{url_for('intro_letter_download', letter_id=lt['id'])}'>Download</a></td></tr>"
                    )
                html += "</tbody></table>"
            html += "</div>"

            html += "<div class='card'><h3>Manage Attachment Documents</h3>"
            html += "<form method='POST' enctype='multipart/form-data'><input type='hidden' name='action' value='upload_doc'>"
            html += "<div class='grid2'>"
            html += (
                "<div><label>Student *</label><select name='adm_no'>"
                + "".join(
                    f"<option value='{escape(st['adm_no'])}'>{escape(st['full_name'])} ({escape(st['adm_no'])})</option>"
                    for st in all_students
                )
                + "</select></div>"
            )
            html += "<div><label>Document Type</label><input name='doc_type' value='Attachment Document'></div>"
            html += "<div><label>Document Title *</label><input name='doc_title' required></div>"
            html += "<div><label>File *</label><input type='file' name='file' required></div>"
            html += "</div><button type='submit'>Upload Document</button></form>"
            if all_docs:
                html += "<h4 style='margin-top:16px'>Uploaded Attachment Documents</h4>"
                html += "<table><thead><tr><th>Student</th><th>Title</th><th>Type</th><th>File</th><th>Actions</th></tr></thead><tbody>"
                for d in all_docs:
                    html += (
                        f"<tr><td>{escape(d['student_name'] or d['adm_no'])} ({escape(d['adm_no'])})</td>"
                        f"<td><b>{escape(d['doc_title'])}</b></td><td>{escape(d['doc_type'])}</td>"
                        f"<td>{escape(d['original_name'] or d['filename'])}</td>"
                        f"<td><a class='btn' style='background:#0f5132;color:#fff;margin-top:0' href='{url_for('document_download', doc_id=d['id'])}'>Download</a>"
                        f"<form method='POST' style='margin:0;display:inline'><input type='hidden' name='action' value='admin_delete_doc'>"
                        f"<input type='hidden' name='doc_id' value='{d['id']}'><button type='submit' class='inline-btn' style='background:#991b1b'>Delete</button></form></td></tr>"
                    )
                html += "</tbody></table>"
            html += "</div>"

            html += f"<div class='card'><h3>Attachee Details, Verification &amp; Completion / Clearance ({escape(dept_filter)})</h3>"
            if not filtered_students:
                html += "<p>No attachees match the selected department filter.</p>"
            else:
                html += "<table><thead><tr><th>Adm No &amp; Name</th><th>Dept &amp; Exam</th><th>Host &amp; Hours</th><th>Verification</th><th>Completion &amp; Clearance</th><th>Edit Attachee</th></tr></thead><tbody>"
                for st in filtered_students:
                    v_st = st["ver_status"] or "Pending"
                    v_cls = "b-app" if v_st == "Verified" else ("b-rej" if v_st == "Needs Review" else "b-pend")
                    c_st = st["clr_status"] or "In Progress"
                    c_cls = "b-app" if c_st == "Cleared" else ("b-rej" if c_st == "Pending Clearance" else "b-pend")
                    html += (
                        f"<tr><td><b>{escape(st['adm_no'])}</b><br>{escape(st['full_name'])}<br><small>{escape(st['phone'] or '')} {escape(st['email'] or '')}</small></td>"
                        f"<td>{escape(st['department'] or '-')}<br><small>{escape(st['exam_body'] or '-')}</small></td>"
                        f"<td><b>{escape(st['host_company'] or 'Not Assigned')}</b><br><small>Hours: {st['approved_hrs']}/{st['total_hrs']} approved</small></td>"
                        f"<td><span class='badge {v_cls}'>{escape(v_st)}</span>"
                        f"<form method='POST' style='margin-top:6px'><input type='hidden' name='action' value='verify_student'>"
                        f"<input type='hidden' name='adm_no' value='{escape(st['adm_no'])}'>"
                        f"<select name='verification_status' style='margin-top:0;padding:5px;font-size:12px'>"
                        f"<option{' selected' if v_st=='Verified' else ''}>Verified</option>"
                        f"<option{' selected' if v_st=='Pending' else ''}>Pending</option>"
                        f"<option{' selected' if v_st=='Needs Review' else ''}>Needs Review</option></select>"
                        f"<input name='verification_notes' value='{escape(st['ver_notes'])}' placeholder='Verification note...' style='margin-top:4px;padding:5px;font-size:12px'>"
                        f"<button type='submit' class='inline-btn' style='margin-top:4px'>Verify</button></form></td>"
                        f"<td><span class='badge {c_cls}'>{escape(c_st)}</span>"
                        f"<form method='POST' style='margin-top:6px'><input type='hidden' name='action' value='admin_clearance'>"
                        f"<input type='hidden' name='adm_no' value='{escape(st['adm_no'])}'>"
                        f"<select name='clearance_status' style='margin-top:0;padding:5px;font-size:12px'>"
                        f"<option{' selected' if c_st=='Cleared' else ''}>Cleared</option>"
                        f"<option{' selected' if c_st=='Pending Clearance' else ''}>Pending Clearance</option>"
                        f"<option{' selected' if c_st=='In Progress' else ''}>In Progress</option></select>"
                        f"<input name='clearance_notes' value='{escape(st['clr_notes'])}' placeholder='Clearance note...' style='margin-top:4px;padding:5px;font-size:12px'>"
                        f"<button type='submit' class='inline-btn' style='margin-top:4px'>Clear</button></form>"
                        f"<div style='margin-top:4px'><a href='{url_for('certificate_view', adm_no=st['adm_no'])}' style='font-size:12px'>Certificate</a></div></td>"
                        f"<td><form method='POST' style='margin:0'><input type='hidden' name='action' value='admin_update_attachee'>"
                        f"<input type='hidden' name='adm_no' value='{escape(st['adm_no'])}'>"
                        f"<input name='full_name' value='{escape(st['full_name'])}' placeholder='Name' style='margin-top:0;padding:5px;font-size:12px'>"
                        f"<input name='host_company' value='{escape(st['host_company'] or '')}' placeholder='Host' style='margin-top:4px;padding:5px;font-size:12px'>"
                        f"<select name='department' style='margin-top:4px;padding:5px;font-size:12px'>{opts(COURSES, st['department'])}</select>"
                        f"<select name='exam_body' style='margin-top:4px;padding:5px;font-size:12px'>{opts(EXAM, st['exam_body'])}</select>"
                        f"<input name='phone' value='{escape(st['phone'] or '')}' placeholder='Phone' style='margin-top:4px;padding:5px;font-size:12px'>"
                        f"<input name='email' value='{escape(st['email'] or '')}' placeholder='Email' style='margin-top:4px;padding:5px;font-size:12px'>"
                        f"<button type='submit' class='inline-btn' style='margin-top:4px'>Save</button></form></td></tr>"
                    )
                html += "</tbody></table>"
            html += "</div>"

            html += f"<div class='card'><h3>Staff / School Supervisor Details &amp; Departments ({escape(dept_filter)})</h3>"
            if not filtered_staff:
                html += "<p>No staff or lecturers match the selected department filter.</p>"
            else:
                html += "<table><thead><tr><th>Service No</th><th>Full Name</th><th>Role</th><th>Department</th><th>Email</th><th>Phone</th></tr></thead><tbody>"
                for sf in filtered_staff:
                    html += (
                        f"<tr><td><b>{escape(sf['service_no'])}</b></td>"
                        f"<td>{escape(sf['full_name'])}</td>"
                        f"<td>{escape(sf['role'] or '-')}</td>"
                        f"<td><b>{escape(sf['department'] or 'Not Set')}</b></td>"
                        f"<td>{escape(sf['email'] or '-')}</td>"
                        f"<td>{escape(sf['phone'] or '-')}</td></tr>"
                    )
                html += "</tbody></table>"
            html += "</div>"

            by_lecturer = {}
            for a in all_assignments:
                key = (a["staff_id"], a["staff_name"], a["staff_role"] or "", a["department"] or "")
                by_lecturer.setdefault(key, []).append(a)

            html += "<div class='card'><h3>Every School Supervisor / Lecturer &amp; Assigned Students</h3>"
            if not all_staff and not all_assignments:
                html += "<p>No lecturers or assignments recorded yet.</p>"
            else:
                html += "<table><thead><tr><th>Lecturer</th><th>Service No</th><th>Department / Role</th><th>Assigned Students</th><th>Count</th></tr></thead><tbody>"
                seen_staff_ids = set()
                for (sid, sname, srole, sdept), items in by_lecturer.items():
                    seen_staff_ids.add(sid)
                    stu_badges = ", ".join(
                        f"{escape(x['student_name'])} ({escape(x['adm_no'])})" for x in items
                    )
                    dept_role = " / ".join([p for p in [sdept, srole] if p]) or "-"
                    html += (
                        f"<tr><td><b>{escape(sname or sid)}</b></td><td>{escape(sid)}</td>"
                        f"<td>{escape(dept_role)}</td><td>{stu_badges}</td><td><b>{len(items)}</b></td></tr>"
                    )
                for sf in all_staff:
                    if sf["service_no"] not in seen_staff_ids:
                        dept_role = " / ".join([p for p in [sf["department"], sf["role"]] if p]) or "-"
                        html += (
                            f"<tr><td><b>{escape(sf['full_name'])}</b></td><td>{escape(sf['service_no'])}</td>"
                            f"<td>{escape(dept_role)}</td><td><em>No students assigned yet</em></td><td>0</td></tr>"
                        )
                html += "</tbody></table>"

                if all_assignments:
                    html += "<h4 style='margin-top:20px'>Manage Individual Assignments</h4>"
                    html += "<table><thead><tr><th>Lecturer</th><th>Student</th><th>Adm No</th><th>Date</th><th>Action</th></tr></thead><tbody>"
                    for a in all_assignments:
                        html += (
                            f"<tr><td>{escape(a['staff_name'])} ({escape(a['staff_id'])})</td>"
                            f"<td>{escape(a['student_name'])}</td><td>{escape(a['adm_no'])}</td>"
                            f"<td>{escape(a['assigned_at'] or '-')}</td>"
                            f"<td><form method='POST' style='margin:0'><input type='hidden' name='action' value='remove_assignment'>"
                            f"<input type='hidden' name='assignment_id' value='{a['id']}'>"
                            f"<button type='submit' class='inline-btn' style='background:#991b1b'>Remove</button></form></td></tr>"
                        )
                    html += "</tbody></table>"
            html += "</div>"

            html += "<div class='card'><h3>Manage User Accounts (Password Reset &amp; Removal)</h3>"
            html += "<div class='grid2'>"
            html += "<form method='POST'><input type='hidden' name='action' value='admin_reset_password'>"
            html += "<h4>Reset Student / Staff Password</h4>"
            html += "<label>Account Type</label><select name='acct_type'><option value='student'>Student</option><option value='staff'>Lecturer / Staff</option></select>"
            html += "<label>Admission / Service Number *</label><input name='target_id' required>"
            html += "<label>New Password (min 4 chars) *</label><input name='new_password' required>"
            html += "<button type='submit'>Reset Password</button></form>"

            html += "<form method='POST'><input type='hidden' name='action' value='admin_delete_account'>"
            html += "<h4>Remove Student / Staff Account</h4>"
            html += "<label>Account Type</label><select name='acct_type'><option value='student'>Student</option><option value='staff'>Lecturer / Staff</option></select>"
            html += "<label>Admission / Service Number *</label><input name='target_id' required>"
            html += "<button type='submit' style='background:#991b1b'>Remove Account</button></form>"
            html += "</div></div>"

            html += "<div class='card'><h3>Recent Attachment Logbook Activity</h3>"
            if not all_logs:
                html += "<p>No log entries recorded yet.</p>"
            else:
                html += "<table><thead><tr><th>Date</th><th>Student</th><th>Department</th><th>Task</th><th>Hours</th><th>Status</th></tr></thead><tbody>"
                for lg in all_logs:
                    st_class = "b-app" if lg["status"] == "Approved" else ("b-rej" if lg["status"] == "Rejected" else "b-pend")
                    html += (
                        f"<tr><td>{escape(lg['log_date'])}</td>"
                        f"<td><b>{escape(lg['student_name'] or lg['adm_no'])}</b> ({escape(lg['adm_no'])})</td>"
                        f"<td>{escape(lg['department'] or '-')}</td>"
                        f"<td>{escape(lg['task_description'])}</td>"
                        f"<td>{lg['hours']}</td>"
                        f"<td><span class='badge {st_class}'>{escape(lg['status'])}</span></td></tr>"
                    )
                html += "</tbody></table>"
            html += "</div>"

            html += "<div class='card'><h3>Student Remarks &amp; Feedback on Hosts</h3>"
            if not all_feedback:
                html += "<p>No host feedback submitted by students yet.</p>"
            else:
                html += "<table><thead><tr><th>Student</th><th>Host</th><th>Rating</th><th>Remark</th><th>Date</th></tr></thead><tbody>"
                for fb in all_feedback:
                    html += (
                        f"<tr><td><b>{escape(fb['student_name'])}</b> ({escape(fb['adm_no'])})</td>"
                        f"<td>{escape(fb['host_company'] or '-')}</td><td>{escape(fb['rating'] or '-')}</td>"
                        f"<td>{escape(fb['remark'])}</td><td>{escape(fb['created_at'] or '-')}</td></tr>"
                    )
                html += "</tbody></table>"
            html += "</div>"

            html += "<div class='card'><h3>Publish College Notice</h3><form method='POST'>"
            html += "<input type='hidden' name='action' value='post_notice'>"
            html += "<label>Title</label><input name='title' required>"
            html += "<label>Message</label><textarea name='body' rows='3' required></textarea>"
            html += "<button type='submit'>Post Notice</button></form></div>"

            html += "<div class='card'><h3>User Messages</h3>"
            for m in all_messages:
                html += (
                    f"<div style='padding:10px 0;border-bottom:1px solid #e5e7eb'>"
                    f"<b>{escape(m['from_name'])}</b> ({escape(m['from_id'])}) - <small>{escape(m['created_at'] or '')}</small>"
                    f"<p style='margin:4px 0'>{escape(m['message'])}</p>"
                    f"<form method='POST' style='margin:0'><input type='hidden' name='action' value='reply_msg'>"
                    f"<input type='hidden' name='msg_id' value='{m['id']}'>"
                    f"<input name='reply' value='{escape(m['reply'] or '')}' placeholder='Write reply...'>"
                    f"<button type='submit' class='inline-btn' style='margin-top:6px'>Save Reply</button></form></div>"
                )
            html += "</div>"

        elif view == "student":
            target_adm = request.args.get("adm_no", uid).strip() if role == "admin" else uid
            student, logs, total, verified, pending = get_student_stats(target_adm)
            lecturers = get_student_lecturers(target_adm)
            prof = conn.execute("SELECT * FROM student_profile WHERE adm_no=?", (target_adm,)).fetchone()
            ver_row = conn.execute("SELECT * FROM student_verifications WHERE adm_no=?", (target_adm,)).fetchone()
            clr_row = conn.execute("SELECT * FROM student_clearance WHERE adm_no=?", (target_adm,)).fetchone()
            docs = conn.execute("SELECT * FROM documents WHERE adm_no=? ORDER BY id DESC", (target_adm,)).fetchall()
            intro_letters = conn.execute(
                "SELECT * FROM introduction_letters WHERE adm_no IN ('ALL', ?) ORDER BY id DESC",
                (target_adm,),
            ).fetchall()
            my_feedback = conn.execute(
                "SELECT * FROM student_host_feedback WHERE adm_no=? ORDER BY id DESC",
                (target_adm,),
            ).fetchall()
            host_certs = conn.execute(
                "SELECT * FROM host_certificates WHERE adm_no=? ORDER BY id DESC",
                (target_adm,),
            ).fetchall()
            sup_remarks = conn.execute(
                "SELECT * FROM supervisor_remarks WHERE adm_no=? ORDER BY id DESC",
                (target_adm,),
            ).fetchall()
            my_responses = conn.execute(
                "SELECT * FROM student_supervisor_responses WHERE adm_no=? ORDER BY id DESC",
                (target_adm,),
            ).fetchall()
            skills_list = conn.execute(
                "SELECT * FROM student_skills_challenges WHERE adm_no=? ORDER BY id DESC",
                (target_adm,),
            ).fetchall()
            final_reports = conn.execute(
                "SELECT * FROM student_final_reports WHERE adm_no=? ORDER BY id DESC",
                (target_adm,),
            ).fetchall()
            attendance_list = conn.execute(
                "SELECT * FROM student_attendance WHERE adm_no=? ORDER BY att_date DESC, id DESC",
                (target_adm,),
            ).fetchall()
            rules_row = conn.execute(
                "SELECT * FROM student_rules_compliance WHERE adm_no=?",
                (target_adm,),
            ).fetchone()
            comp_list = COMP.get(student["department"], DEF_COMP) if student else DEF_COMP

            if role == "admin":
                all_stu = conn.execute("SELECT adm_no, full_name FROM students ORDER BY adm_no").fetchall()
                html += "<div class='card'><form method='GET'><input type='hidden' name='view' value='student'>"
                html += "<label>Select Student to Inspect</label><select name='adm_no' onchange='this.form.submit()'>"
                for s in all_stu:
                    sel = " selected" if s["adm_no"] == target_adm else ""
                    html += f"<option value='{escape(s['adm_no'])}'{sel}>{escape(s['full_name'])} ({escape(s['adm_no'])})</option>"
                html += "</select></form></div>"

            v_status = (ver_row["status"] if ver_row and ver_row["status"] else "Pending")
            v_class = "b-app" if v_status == "Verified" else ("b-rej" if v_status == "Needs Review" else "b-pend")
            c_status = (clr_row["clearance_status"] if clr_row and clr_row["clearance_status"] else "In Progress")
            c_class = "b-app" if c_status == "Cleared" else ("b-rej" if c_status == "Pending Clearance" else "b-pend")
            present_days = sum(1 for a in attendance_list if a["status"] == "Present")
            rules_badge = (
                "<span class='badge b-app'>Observed &amp; Confirmed</span>"
                if (rules_row and rules_row["agreed_rules"])
                else "<span class='badge b-pend'>Pending Confirmation</span>"
            )

            html += (
                "<div class='card'><h3>Student Verification, Clearance &amp; Conduct Status</h3>"
                f"<p><b>Verification:</b> <span class='badge {v_class}'>{escape(v_status)}</span> &middot; "
                f"<b>Completion / Clearance:</b> <span class='badge {c_class}'>{escape(c_status)}</span> &middot; "
                f"<b>Company Rules:</b> {rules_badge}</p>"
                + (f"<p style='margin:0;font-size:13px'><b>Clearance Note:</b> {escape(clr_row['clearance_notes'])}</p>" if clr_row and clr_row["clearance_notes"] else "")
                + "</div>"
            )

            # Original Introduction Letters Download Card
            html += "<div class='card'><h3>Original Introduction Letter</h3>"
            if not intro_letters:
                html += "<p>No original introduction letter has been uploaded for your account yet.</p>"
            else:
                html += "<table><thead><tr><th>Title</th><th>File</th><th>Uploaded</th><th>Download</th></tr></thead><tbody>"
                for lt in intro_letters:
                    html += (
                        f"<tr><td><b>{escape(lt['title'])}</b></td>"
                        f"<td>{escape(lt['original_name'] or lt['filename'])}</td>"
                        f"<td>{escape(lt['uploaded_at'] or '-')}</td>"
                        f"<td><a class='btn' style='background:#0f5132;color:#fff' href='{url_for('intro_letter_download', letter_id=lt['id'])}'>Download Letter</a></td></tr>"
                    )
                html += "</tbody></table>"
            html += "</div>"

            html += (
                "<div class='statgrid'>"
                f"<div class='stat'><b>{total} hrs</b>Total Logged</div>"
                f"<div class='stat'><b>{verified} hrs</b>Approved Hours</div>"
                f"<div class='stat'><b>{present_days} days</b>Present Attendance</div>"
                f"<div class='stat'><b>{len(final_reports)}</b>Final Reports</div>"
                "</div>"
            )

            html += (
                "<div class='card'><h3>Completion Certificate</h3>"
                "<p>Download or print your official Attachment Completion Certificate containing all required signatory fields.</p>"
                f"<a class='btn' style='background:#0f5132;color:#fff' href='{url_for('certificate_download', adm_no=target_adm)}'>Download Certificate File (.html)</a>"
                f"<a class='btn' style='background:#ffc107;color:#0f5132' href='{url_for('certificate_view', adm_no=target_adm)}'>Print / Save as PDF</a>"
                "</div>"
            )

            if host_certs:
                html += "<div class='card'><h3>Host Supervisor Completion Certificates</h3>"
                html += "<table><thead><tr><th>Ref</th><th>Host Organization</th><th>Status</th><th>View / Download</th></tr></thead><tbody>"
                for hc in host_certs:
                    html += (
                        f"<tr><td><b>{escape(hc['cert_ref'] or str(hc['id']))}</b></td>"
                        f"<td>{escape(hc['company_name'] or '-')}</td>"
                        f"<td><span class='badge b-app'>{escape(hc['verified_status'] or 'Verified')}</span></td>"
                        f"<td><a class='btn' style='background:#0f5132;color:#fff' href='{url_for('host_certificate_view', cert_id=hc['id'])}'>Open Certificate</a></td></tr>"
                    )
                html += "</tbody></table></div>"

            html += render_lecturer_assignments_card(lecturers, "Assigned Lecturers / Assessors")

            # 1. Update Personal Details & Profile
            html += "<div class='card'><h3>Update Personal &amp; Attachment Details</h3><form method='POST'>"
            html += "<input type='hidden' name='action' value='save_profile'>"
            html += f"<input type='hidden' name='adm_no' value='{escape(target_adm)}'>"
            html += "<div class='grid2'>"
            html += f"<div><label>Full Name</label><input name='full_name' value='{escape((student['full_name'] if student else '') or '')}'></div>"
            html += f"<div><label>Phone Number</label><input name='phone' value='{escape((student['phone'] if student else '') or '')}'></div>"
            html += f"<div><label>Email Address</label><input type='email' name='email' value='{escape((student['email'] if student else '') or '')}'></div>"
            html += f"<div><label>Host Organization</label><input name='host_company' value='{escape((student['host_company'] if student else '') or '')}'></div>"
            html += f"<div><label>National ID</label><input name='id_number' value='{escape((prof['id_number'] if prof else '') or '')}'></div>"
            html += f"<div><label>Year / Semester</label><input name='year_semester' value='{escape((prof['year_semester'] if prof else '') or '')}'></div>"
            html += f"<div><label>Insurance Cover</label><input name='insurance' value='{escape((prof['insurance'] if prof else '') or '')}'></div>"
            html += f"<div><label>Home County</label><input name='county' value='{escape((prof['county'] if prof else '') or '')}'></div>"
            html += f"<div><label>Start Date</label><input type='date' name='start_date' value='{escape((prof['start_date'] if prof else '') or '')}'></div>"
            html += f"<div><label>End Date</label><input type='date' name='end_date' value='{escape((prof['end_date'] if prof else '') or '')}'></div>"
            html += f"<div><label>Host Town</label><input name='host_town' value='{escape((prof['host_town'] if prof else '') or '')}'></div>"
            html += f"<div><label>Host Department</label><input name='host_dept' value='{escape((prof['host_dept'] if prof else '') or '')}'></div>"
            html += f"<div><label>Host Supervisor Name</label><input name='sup_name' value='{escape((prof['sup_name'] if prof else '') or '')}'></div>"
            html += f"<div><label>Host Supervisor Phone</label><input name='sup_phone' value='{escape((prof['sup_phone'] if prof else '') or '')}'></div>"
            html += f"<div><label>Next of Kin</label><input name='next_kin' value='{escape((prof['next_kin'] if prof else '') or '')}'></div>"
            html += f"<div><label>Next of Kin Phone</label><input name='next_phone' value='{escape((prof['next_phone'] if prof else '') or '')}'></div>"
            html += "</div><button type='submit'>Update Personal Details</button></form></div>"

            # Upload Required Documents
            html += "<div class='card'><h3>Upload Required Attachment Documents</h3><form method='POST' enctype='multipart/form-data'>"
            html += "<input type='hidden' name='action' value='upload_doc'>"
            html += f"<input type='hidden' name='adm_no' value='{escape(target_adm)}'>"
            html += "<div class='grid2'>"
            html += (
                "<div><label>Document Type</label><select name='doc_type'>"
                "<option>Acceptance Letter</option><option>Logbook / Letter</option><option>Insurance / ID Copy</option><option>Supporting Document</option>"
                "</select></div>"
            )
            html += "<div><label>Document Title *</label><input name='doc_title' required placeholder='e.g. Host Acceptance Letter'></div>"
            html += "</div>"
            html += "<label>File (pdf, png, jpg, jpeg, doc, docx) *</label><input type='file' name='file' required>"
            html += "<button type='submit'>Upload Document</button></form>"
            if docs:
                html += "<table><thead><tr><th>Title</th><th>Type</th><th>File</th><th>Download</th></tr></thead><tbody>"
                for d in docs:
                    html += (
                        f"<tr><td>{escape(d['doc_title'])}</td><td>{escape(d['doc_type'])}</td>"
                        f"<td>{escape(d['original_name'] or d['filename'])}</td>"
                        f"<td><a class='btn' style='background:#0f5132;color:#fff;margin-top:0' href='{url_for('document_download', doc_id=d['id'])}'>Download</a></td></tr>"
                    )
                html += "</tbody></table>"
            html += "</div>"

            # 2. Record & Submit Daily Logbook Entries
            html += "<div class='card'><h3>Record &amp; Submit Daily Logbook Entries</h3><form method='POST'>"
            html += "<input type='hidden' name='action' value='add_log'>"
            html += f"<input type='hidden' name='adm_no' value='{escape(target_adm)}'>"
            html += "<div class='grid2'>"
            html += f"<div><label>Date *</label><input type='date' name='log_date' value='{datetime.now().strftime('%Y-%m-%d')}' required></div>"
            html += f"<div><label>Competency *</label><select name='competency'>{opts(comp_list)}</select></div>"
            html += "</div>"
            html += "<label>Hours Worked *</label><input type='number' name='hours' min='1' max='24' value='8' required>"
            html += "<label>Task Description *</label><textarea name='task_description' rows='3' required></textarea>"
            html += "<button type='submit'>Submit Logbook Entry</button></form>"

            html += "<h4 style='margin-top:18px'>Submitted Daily Logbook Entries</h4>"
            if not logs:
                html += "<p>No log entries yet.</p>"
            else:
                html += "<table><thead><tr><th>Date</th><th>Competency</th><th>Task</th><th>Hours</th><th>Status</th><th>Verified By / Note</th></tr></thead><tbody>"
                for lg in reversed(logs):
                    st_class = "b-app" if lg["status"] == "Approved" else ("b-rej" if lg["status"] == "Rejected" else "b-pend")
                    ver_info = escape(lg["verified_by"] or "-")
                    if lg["supervisor_remark"]:
                        ver_info += f"<br><small>Remark: {escape(lg['supervisor_remark'])}</small>"
                    html += (
                        f"<tr><td>{escape(lg['log_date'])}</td><td>{escape(lg['competency'])}</td>"
                        f"<td>{escape(lg['task_description'])}</td><td>{lg['hours']}</td>"
                        f"<td><span class='badge {st_class}'>{escape(lg['status'])}</span></td>"
                        f"<td>{ver_info}</td></tr>"
                    )
                html += "</tbody></table>"
            html += "</div>"

            # 3. Record Skills Acquired & Challenges Encountered
            html += "<div class='card'><h3>Record Skills Acquired &amp; Challenges Encountered</h3><form method='POST'>"
            html += "<input type='hidden' name='action' value='save_skills_challenges'>"
            html += f"<input type='hidden' name='adm_no' value='{escape(target_adm)}'>"
            html += f"<label>Date</label><input type='date' name='entry_date' value='{datetime.now().strftime('%Y-%m-%d')}'>"
            html += "<label>Skills Acquired *</label><textarea name='skills_acquired' rows='2' required placeholder='e.g. VLAN configuration, troubleshooting client PCs, report documentation...'></textarea>"
            html += "<label>Challenges Encountered</label><textarea name='challenges_encountered' rows='2' placeholder='e.g. Limited test hardware, unfamiliar legacy system...'></textarea>"
            html += "<label>How Challenges Were Addressed / Resolved</label><textarea name='how_resolved' rows='2' placeholder='e.g. Consulted supervisor, reviewed manuals, used sandbox environment...'></textarea>"
            html += "<button type='submit'>Save Skills &amp; Challenges</button></form>"
            if skills_list:
                html += "<h4 style='margin-top:16px'>Recorded Skills &amp; Challenges</h4>"
                html += "<table><thead><tr><th>Date</th><th>Skills Acquired</th><th>Challenges Encountered</th><th>Resolution</th></tr></thead><tbody>"
                for sk in skills_list:
                    html += (
                        f"<tr><td>{escape(sk['entry_date'] or '-')}</td>"
                        f"<td>{escape(sk['skills_acquired'] or '-')}</td>"
                        f"<td>{escape(sk['challenges_encountered'] or '-')}</td>"
                        f"<td>{escape(sk['how_resolved'] or '-')}</td></tr>"
                    )
                html += "</tbody></table>"
            html += "</div>"

            # 4. Prepare & Submit Final Attachment Report
            html += "<div class='card'><h3>Prepare &amp; Submit Final Attachment Report</h3><form method='POST' enctype='multipart/form-data'>"
            html += "<input type='hidden' name='action' value='submit_final_report'>"
            html += f"<input type='hidden' name='adm_no' value='{escape(target_adm)}'>"
            html += "<div class='grid2'>"
            html += "<div><label>Report Title *</label><input name='report_title' value='Final Industrial Attachment Report' required></div>"
            html += "<div><label>Submission Status</label><select name='status'><option value='Submitted' selected>Submitted</option><option value='Draft'>Draft</option></select></div>"
            html += "</div>"
            html += "<label>Executive Summary &amp; Overview *</label><textarea name='executive_summary' rows='3' placeholder='Summarize your organization, attachment period, main assignments, and overall experience...'></textarea>"
            html += "<label>Key Learnings &amp; Outcomes</label><textarea name='key_learnings' rows='2' placeholder='Highlight major practical skills and contributions...'></textarea>"
            html += "<label>Recommendations</label><textarea name='recommendations' rows='2' placeholder='Recommendations for the host organization and college...'></textarea>"
            html += "<label>Attach Final Report Document (pdf, doc, docx, etc. - Optional)</label><input type='file' name='report_file'>"
            html += "<button type='submit'>Submit Final Attachment Report</button></form>"
            if final_reports:
                html += "<h4 style='margin-top:16px'>Submitted Final Reports</h4>"
                html += "<table><thead><tr><th>Title</th><th>Status</th><th>Summary &amp; Learnings</th><th>File</th><th>Date</th></tr></thead><tbody>"
                for fr in final_reports:
                    st_c = "b-app" if fr["status"] == "Submitted" else "b-pend"
                    dl_html = (
                        f"<a href='{url_for('final_report_download', report_id=fr['id'])}'>{escape(fr['report_original_name'] or 'Download')}</a>"
                        if fr["report_filename"]
                        else "-"
                    )
                    html += (
                        f"<tr><td><b>{escape(fr['report_title'])}</b></td>"
                        f"<td><span class='badge {st_c}'>{escape(fr['status'])}</span></td>"
                        f"<td>{escape(fr['executive_summary'] or '-')}"
                        + (f"<br><small><b>Learnings:</b> {escape(fr['key_learnings'])}</small>" if fr["key_learnings"] else "")
                        + f"</td><td>{dl_html}</td><td>{escape(fr['submitted_at'] or '-')}</td></tr>"
                    )
                html += "</tbody></table>"
            html += "</div>"

            # 5. Respond to Supervisor's Comments & Corrections
            html += "<div class='card'><h3>Supervisor Comments &amp; Student Responses / Corrections</h3>"
            if sup_remarks:
                html += "<h4>Supervisor Remarks &amp; Evaluations</h4>"
                for sr in sup_remarks:
                    html += (
                        f"<div style='padding:8px 0;border-bottom:1px solid #e5e7eb'>"
                        f"<b>{escape(sr['supervisor_name'] or 'Supervisor')}</b> ({escape(sr['company_name'] or '')}) &middot; "
                        f"<span class='badge b-app'>{escape(sr['overall_rating'] or 'Good')}</span> <small>({escape(sr['remark_date'] or '')})</small>"
                        f"<p style='margin:4px 0 0 0'>{escape(sr['remarks'])}</p></div>"
                    )
            log_notes = [lg for lg in logs if lg["supervisor_remark"] or lg["status"] == "Rejected"]
            if log_notes:
                html += "<h4 style='margin-top:12px'>Logbook Comments / Corrections</h4>"
                for ln in reversed(log_notes):
                    html += (
                        f"<div style='padding:8px 0;border-bottom:1px solid #e5e7eb'>"
                        f"<b>Log #{ln['id']} ({escape(ln['log_date'])})</b> &middot; Status: <b>{escape(ln['status'])}</b>"
                        f"<p style='margin:4px 0 0 0'>{escape(ln['supervisor_remark'] or 'Requires review/correction')}</p></div>"
                    )

            html += "<form method='POST' style='margin-top:14px'><input type='hidden' name='action' value='respond_supervisor'>"
            html += f"<input type='hidden' name='adm_no' value='{escape(target_adm)}'>"
            html += "<label>Comment / Correction Referenced</label><input name='reference_note' placeholder='e.g. Supervisor evaluation remark or Log entry correction'>"
            html += "<label>Your Response to Supervisor *</label><textarea name='response_text' rows='2' required placeholder='Respond to feedback, clarify tasks, or explain corrections...'></textarea>"
            html += "<label>Corrections / Updates Made</label><textarea name='correction_action' rows='2' placeholder='Describe any updates made to your logs, skills, or report...'></textarea>"
            html += "<button type='submit'>Submit Response to Supervisor</button></form>"

            if my_responses:
                html += "<h4 style='margin-top:16px'>Your Submitted Responses</h4>"
                for mr in my_responses:
                    html += (
                        f"<div style='padding:8px 0;border-bottom:1px solid #e5e7eb'>"
                        f"<b>Ref:</b> {escape(mr['reference_note'] or '-')} <small>({escape(mr['responded_at'] or '')})</small>"
                        f"<p style='margin:4px 0 0 0'><b>Response:</b> {escape(mr['response_text'])}</p>"
                        + (f"<p style='margin:2px 0 0 0;color:#0f5132'><b>Corrections:</b> {escape(mr['correction_action'])}</p>" if mr["correction_action"] else "")
                        + "</div>"
                    )
            html += "</div>"

            # 6. Observe Company Rules & Maintain Attendance
            html += "<div class='grid2'>"
            html += "<div class='card'><h3>Maintain Daily Attendance</h3><form method='POST'>"
            html += "<input type='hidden' name='action' value='log_attendance'>"
            html += f"<input type='hidden' name='adm_no' value='{escape(target_adm)}'>"
            html += f"<label>Date *</label><input type='date' name='att_date' value='{datetime.now().strftime('%Y-%m-%d')}' required>"
            html += "<label>Attendance Status</label><select name='att_status'><option selected>Present</option><option>Late</option><option>Excused</option><option>Absent</option></select>"
            html += "<div class='grid2'>"
            html += "<div><label>Time In</label><input type='time' name='time_in' value='08:00'></div>"
            html += "<div><label>Time Out</label><input type='time' name='time_out' value='17:00'></div>"
            html += "</div>"
            html += "<label>Attendance Notes</label><input name='notes' placeholder='Optional note...'>"
            html += "<button type='submit'>Record Attendance</button></form>"
            if attendance_list:
                html += "<h4 style='margin-top:14px'>Attendance Log</h4>"
                html += "<table><thead><tr><th>Date</th><th>Status</th><th>Time</th><th>Notes</th></tr></thead><tbody>"
                for att in attendance_list[:15]:
                    a_cls = "b-app" if att["status"] == "Present" else ("b-rej" if att["status"] == "Absent" else "b-pend")
                    html += (
                        f"<tr><td>{escape(att['att_date'])}</td>"
                        f"<td><span class='badge {a_cls}'>{escape(att['status'])}</span></td>"
                        f"<td>{escape(att['time_in'] or '-')} - {escape(att['time_out'] or '-')}</td>"
                        f"<td>{escape(att['notes'] or '-')}</td></tr>"
                    )
                html += "</tbody></table>"
            html += "</div>"

            html += "<div class='card'><h3>Observe Company Rules &amp; Conduct</h3><form method='POST'>"
            html += "<input type='hidden' name='action' value='save_rules_compliance'>"
            html += f"<input type='hidden' name='adm_no' value='{escape(target_adm)}'>"
            html += "<p style='font-size:13px;color:#374151'>Observe punctuality, workplace safety/PPE, confidentiality, data security, and host organizational policies throughout attachment.</p>"
            checked_attr = " checked" if (rules_row and rules_row["agreed_rules"]) else ""
            html += (
                f"<label style='font-weight:700;margin-top:10px'>"
                f"<input type='checkbox' name='agreed_rules' value='yes'{checked_attr} style='width:auto;margin-right:8px'>"
                f"I confirm that I observe host company rules, safety, and conduct guidelines.</label>"
            )
            html += f"<label>Conduct / Compliance Notes</label><textarea name='rules_notes' rows='3' placeholder='Optional notes on safety gear, dress code, or company policies...'>{escape((rules_row['rules_notes'] if rules_row else '') or '')}</textarea>"
            html += "<button type='submit'>Save Rules Compliance</button></form>"
            if rules_row and rules_row["updated_at"]:
                html += f"<p style='margin-top:10px;font-size:12px;color:#065f46'>Last confirmed: <b>{escape(rules_row['updated_at'])}</b></p>"
            html += "</div></div>"

            # Student Remark / Feedback about Host
            html += "<div class='card'><h3>Write Remark or Feedback About Your Host</h3>"
            html += "<form method='POST'><input type='hidden' name='action' value='host_feedback'>"
            html += f"<input type='hidden' name='adm_no' value='{escape(target_adm)}'>"
            html += "<div class='grid2'>"
            html += f"<div><label>Host Organization</label><input name='host_company' value='{escape((student['host_company'] if student else '') or '')}'></div>"
            html += "<div><label>Experience Rating</label><select name='rating'><option>Excellent</option><option>Very Good</option><option selected>Good</option><option>Fair</option><option>Needs Improvement</option></select></div>"
            html += "</div>"
            html += "<label>Your Remark / Feedback *</label><textarea name='remark' rows='3' required placeholder='Share your experience, mentorship, safety, or tasks at the host organization...'></textarea>"
            html += "<button type='submit'>Submit Host Feedback</button></form>"
            if my_feedback:
                html += "<h4 style='margin-top:16px'>Your Submitted Host Remarks</h4>"
                for fb in my_feedback:
                    html += (
                        f"<div style='padding:10px 0;border-bottom:1px solid #e5e7eb'>"
                        f"<b>{escape(fb['host_company'] or 'Host')}</b> &middot; <span class='badge b-app'>{escape(fb['rating'] or 'Good')}</span> "
                        f"<small style='color:#6b7280'>({escape(fb['created_at'] or '')})</small>"
                        f"<p style='margin:4px 0 0 0'>{escape(fb['remark'])}</p></div>"
                    )
            html += "</div>"

        else:
            if role == "staff":
                assigned_rows = conn.execute(
                    """
                    SELECT a.adm_no, a.assigned_at, s.full_name, s.department, s.host_company, s.phone
                    FROM assignments a
                    LEFT JOIN students s ON a.adm_no = s.adm_no
                    WHERE a.staff_id=?
                    ORDER BY a.assigned_at DESC
                    """,
                    (uid,),
                ).fetchall()
                html += "<div class='card'><h3>My Assigned Students</h3>"
                if not assigned_rows:
                    html += "<p>No students assigned to you yet.</p>"
                else:
                    html += "<table><thead><tr><th>Adm No</th><th>Student</th><th>Course</th><th>Host</th><th>Phone</th></tr></thead><tbody>"
                    for r in assigned_rows:
                        html += (
                            f"<tr><td>{escape(r['adm_no'])}</td><td><b>{escape(r['full_name'] or r['adm_no'])}</b></td>"
                            f"<td>{escape(r['department'] or '-')}</td><td>{escape(r['host_company'] or '-')}</td>"
                            f"<td>{escape(r['phone'] or '-')}</td></tr>"
                        )
                    html += "</tbody></table>"
                html += "</div>"
                pending_logs = conn.execute(
                    """
                    SELECT l.*, s.full_name AS student_name
                    FROM logs l
                    LEFT JOIN students s ON l.adm_no = s.adm_no
                    WHERE l.adm_no IN (SELECT adm_no FROM assignments WHERE staff_id=?)
                    ORDER BY l.id DESC
                    """,
                    (uid,),
                ).fetchall()
            else:
                pending_logs = conn.execute(
                    """
                    SELECT l.*, s.full_name AS student_name
                    FROM logs l
                    LEFT JOIN students s ON l.adm_no = s.adm_no
                    ORDER BY l.id DESC
                    """
                ).fetchall()

            html += "<div class='card'><h3>Student Log Verification</h3>"
            if not pending_logs:
                html += "<p>No log entries available for review.</p>"
            else:
                html += "<table><thead><tr><th>Adm No</th><th>Student</th><th>Date</th><th>Task</th><th>Hours</th><th>Status</th><th>Verify</th></tr></thead><tbody>"
                for lg in pending_logs:
                    st_class = "b-app" if lg["status"] == "Approved" else ("b-rej" if lg["status"] == "Rejected" else "b-pend")
                    html += (
                        f"<tr><td>{escape(lg['adm_no'])}</td><td>{escape(lg['student_name'] or lg['adm_no'])}</td>"
                        f"<td>{escape(lg['log_date'])}</td><td>{escape(lg['task_description'])}</td><td>{lg['hours']}</td>"
                        f"<td><span class='badge {st_class}'>{escape(lg['status'])}</span></td>"
                        f"<td><form method='POST' style='margin:0;display:flex;gap:4px'>"
                        f"<input type='hidden' name='action' value='verify_log'>"
                        f"<input type='hidden' name='log_id' value='{lg['id']}'>"
                        f"<select name='status' style='width:auto;margin:0;padding:5px'>"
                        f"<option{' selected' if lg['status']=='Approved' else ''}>Approved</option>"
                        f"<option{' selected' if lg['status']=='Rejected' else ''}>Rejected</option>"
                        f"<option{' selected' if lg['status']=='Pending' else ''}>Pending</option>"
                        f"</select><button type='submit' class='inline-btn'>Save</button></form></td></tr>"
                    )
                html += "</tbody></table>"
            html += "</div>"

        if role != "admin":
            my_msgs = conn.execute("SELECT * FROM messages WHERE from_id=? ORDER BY id DESC", (uid,)).fetchall()
            html += "<div class='card'><h3>Send Message to Admin</h3><form method='POST'>"
            html += "<input type='hidden' name='action' value='send_msg'>"
            html += "<textarea name='message' rows='2' required placeholder='Write a question or note...'></textarea>"
            html += "<button type='submit'>Send Message</button></form>"
            for m in my_msgs:
                html += (
                    f"<div style='padding:8px 0;border-top:1px solid #e5e7eb;margin-top:8px'>"
                    f"<small>{escape(m['created_at'] or '')}</small><p style='margin:3px 0'>{escape(m['message'])}</p>"
                    f"<p style='margin:3px 0;color:#0f5132'><b>Reply:</b> {escape(m['reply'] or 'Awaiting reply')}</p></div>"
                )
            html += "</div>"
    finally:
        conn.close()

    html += "</div>"
    return html + foot()


@app.route("/supervisor/dashboard", methods=["GET", "POST"])
def supervisor_dashboard():
    if not logged_in() or session.get("role") not in ("supervisor", "admin"):
        return redirect(url_for("supervisor_login"))

    msg_ok = ""
    msg_err = ""
    sup_name = session.get("name", "Host Supervisor")
    sup_email = session.get("user_id", "")
    comp_name = session.get("company_name", "Host Organization")

    conn = db()
    try:
        if request.method == "POST":
            action = request.form.get("action", "submit_remark")
            if action == "verify_logbook":
                log_id = request.form.get("log_id", "").strip()
                new_status = request.form.get("status", "Approved").strip()
                sup_remark = request.form.get("supervisor_remark", "").strip()
                sup_rating = request.form.get("supervisor_rating", "Good").strip()
                if new_status not in ("Approved", "Rejected", "Pending"):
                    new_status = "Pending"
                conn.execute(
                    """
                    UPDATE logs
                    SET status=?, verified_at=?, verified_by=?,
                        supervisor_name=?, supervisor_email=?, supervisor_company=?,
                        supervisor_remark=?, supervisor_rating=?
                    WHERE id=?
                    """,
                    (
                        new_status,
                        datetime.now().strftime("%Y-%m-%d %H:%M"),
                        f"{sup_name} (Host)",
                        sup_name,
                        sup_email,
                        comp_name,
                        sup_remark,
                        sup_rating,
                        log_id,
                    ),
                )
                conn.commit()
                msg_ok = f"Logbook entry #{log_id} updated to {new_status}."

            elif action == "issue_host_certificate":
                adm_no = request.form.get("adm_no", "").strip()
                rating = request.form.get("rating", "Very Good").strip()
                ver_status = request.form.get("verified_status", "Verified by Host").strip()
                cert_text = request.form.get("certificate_text", "").strip()
                st_row = conn.execute("SELECT full_name, host_company FROM students WHERE adm_no=?", (adm_no,)).fetchone()
                if not adm_no or not cert_text:
                    msg_err = "Please select a student and write the completion certificate text."
                else:
                    st_name = st_row["full_name"] if st_row else adm_no
                    org_name = (st_row["host_company"] if st_row and st_row["host_company"] and st_row["host_company"] != "Not Assigned Yet" else "") or comp_name
                    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                    today_str = datetime.now().strftime("%Y-%m-%d")
                    cert_ref = f"HOST-{adm_no}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
                    conn.execute(
                        """
                        INSERT INTO host_certificates (
                            adm_no, student_name, company_name, supervisor_name, supervisor_email,
                            certificate_text, rating, verified_status, verified_at, issued_date, cert_ref
                        ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
                        """,
                        (
                            adm_no,
                            st_name,
                            org_name,
                            sup_name,
                            sup_email,
                            cert_text,
                            rating,
                            ver_status,
                            now_str if "Verified" in ver_status else "",
                            today_str,
                            cert_ref,
                        ),
                    )
                    conn.commit()
                    msg_ok = f"Host Certificate of Completion ({cert_ref}) saved for {st_name} ({adm_no})."

            elif action == "verify_host_certificate":
                cert_id = request.form.get("cert_id", "").strip()
                ver_status = request.form.get("verified_status", "Verified by Host").strip()
                conn.execute(
                    "UPDATE host_certificates SET verified_status=?, verified_at=? WHERE id=?",
                    (ver_status, datetime.now().strftime("%Y-%m-%d %H:%M"), cert_id),
                )
                conn.commit()
                msg_ok = f"Certificate #{cert_id} status updated to {ver_status}."

            else:
                adm_no = request.form.get("adm_no", "").strip()
                rating = request.form.get("overall_rating", "Good").strip()
                remarks = request.form.get("remarks", "").strip()
                rec = request.form.get("recommendation", "Recommended").strip()
                if adm_no and remarks:
                    conn.execute(
                        """
                        INSERT INTO supervisor_remarks (adm_no, supervisor_name, supervisor_email, company_name, remark_date, overall_rating, remarks, recommendation)
                        VALUES (?,?,?,?,?,?,?,?)
                        """,
                        (adm_no, sup_name, sup_email, comp_name, datetime.now().strftime("%Y-%m-%d"), rating, remarks, rec),
                    )
                    conn.commit()
                    msg_ok = "Supervisor remark submitted."
                else:
                    msg_err = "Please select a student and enter remarks."

        students = conn.execute("SELECT adm_no, full_name, department, host_company FROM students ORDER BY adm_no").fetchall()
        student_logs = conn.execute(
            """
            SELECT l.*, s.full_name AS student_name, s.department
            FROM logs l
            LEFT JOIN students s ON l.adm_no = s.adm_no
            ORDER BY l.id DESC
            """
        ).fetchall()
        host_certs = conn.execute("SELECT * FROM host_certificates ORDER BY id DESC").fetchall()
        remarks_list = conn.execute("SELECT * FROM supervisor_remarks ORDER BY id DESC").fetchall()
    finally:
        conn.close()

    html = head("Host Supervisor Portal") + "<div class='container'>"
    html += render_welcome_and_roles()
    if session.get("role") == "admin":
        html += render_all_portals_switcher("supervisor")
    if msg_ok:
        html += f"<div class='ok'>{escape(msg_ok)}</div>"
    if msg_err:
        html += f"<div class='err'>{escape(msg_err)}</div>"

    html += "<div class='card'><h3>Verify Student Logbook Entries</h3>"
    if not student_logs:
        html += "<p>No student logbook entries submitted yet.</p>"
    else:
        html += "<table><thead><tr><th>Adm No</th><th>Student</th><th>Date</th><th>Task &amp; Competency</th><th>Hours</th><th>Status</th><th>Host Verification</th></tr></thead><tbody>"
        for lg in student_logs:
            st_class = "b-app" if lg["status"] == "Approved" else ("b-rej" if lg["status"] == "Rejected" else "b-pend")
            html += (
                f"<tr><td><b>{escape(lg['adm_no'])}</b></td>"
                f"<td>{escape(lg['student_name'] or lg['adm_no'])}<br><small>{escape(lg['department'] or '')}</small></td>"
                f"<td>{escape(lg['log_date'])}</td>"
                f"<td><b>{escape(lg['competency'] or 'Task')}</b>: {escape(lg['task_description'])}"
                + (f"<br><small style='color:#0f5132'>Host Note: {escape(lg['supervisor_remark'])}</small>" if lg["supervisor_remark"] else "")
                + f"</td><td>{lg['hours']}</td>"
                f"<td><span class='badge {st_class}'>{escape(lg['status'])}</span></td>"
                f"<td><form method='POST' style='margin:0'>"
                f"<input type='hidden' name='action' value='verify_logbook'>"
                f"<input type='hidden' name='log_id' value='{lg['id']}'>"
                f"<select name='status' style='margin-top:0;padding:5px;font-size:12px'>"
                f"<option{' selected' if lg['status']=='Approved' else ''}>Approved</option>"
                f"<option{' selected' if lg['status']=='Rejected' else ''}>Rejected</option>"
                f"<option{' selected' if lg['status']=='Pending' else ''}>Pending</option>"
                f"</select>"
                f"<input name='supervisor_remark' value='{escape(lg['supervisor_remark'] or '')}' placeholder='Host remark...' style='margin-top:4px;padding:5px;font-size:12px'>"
                f"<button type='submit' class='inline-btn' style='margin-top:4px'>Verify Log</button></form></td></tr>"
            )
        html += "</tbody></table>"
    html += "</div>"

    html += "<div class='card'><h3>Write &amp; Verify Host Certificate of Completion</h3>"
    html += "<form method='POST'><input type='hidden' name='action' value='issue_host_certificate'>"
    html += "<div class='grid2'>"
    html += (
        "<div><label>Student *</label><select name='adm_no'>"
        + "".join(
            f"<option value='{escape(s['adm_no'])}'>{escape(s['full_name'])} ({escape(s['adm_no'])})</option>"
            for s in students
        )
        + "</select></div>"
    )
    html += (
        "<div><label>Verification Status</label><select name='verified_status'>"
        "<option selected>Verified by Host</option><option>Pending Verification</option><option>Completed &amp; Verified</option>"
        "</select></div>"
    )
    html += "</div>"
    html += "<label>Performance Rating</label><select name='rating'><option>Excellent</option><option selected>Very Good</option><option>Good</option><option>Satisfactory</option></select>"
    html += "<label>Certificate of Completion Statement *</label><textarea name='certificate_text' rows='4' required placeholder='Write the host completion certificate statement confirming duties performed, conduct, and completion...'></textarea>"
    html += "<button type='submit'>Save &amp; Verify Host Certificate</button></form>"

    if host_certs:
        html += "<h4 style='margin-top:20px'>Issued Host Certificates</h4>"
        html += "<table><thead><tr><th>Ref</th><th>Student</th><th>Rating</th><th>Verification</th><th>Actions</th></tr></thead><tbody>"
        for hc in host_certs:
            html += (
                f"<tr><td><b>{escape(hc['cert_ref'] or str(hc['id']))}</b></td>"
                f"<td>{escape(hc['student_name'])} ({escape(hc['adm_no'])})</td>"
                f"<td>{escape(hc['rating'] or '-')}</td>"
                f"<td><span class='badge b-app'>{escape(hc['verified_status'] or 'Verified')}</span></td>"
                f"<td><form method='POST' style='margin:0;display:inline-flex;gap:4px;align-items:center'>"
                f"<input type='hidden' name='action' value='verify_host_certificate'>"
                f"<input type='hidden' name='cert_id' value='{hc['id']}'>"
                f"<select name='verified_status' style='width:auto;margin:0;padding:5px;font-size:12px'>"
                f"<option{' selected' if hc['verified_status']=='Verified by Host' else ''}>Verified by Host</option>"
                f"<option{' selected' if hc['verified_status']=='Completed & Verified' else ''}>Completed &amp; Verified</option>"
                f"<option{' selected' if hc['verified_status']=='Pending Verification' else ''}>Pending Verification</option>"
                f"</select>"
                f"<button type='submit' class='inline-btn'>Verify</button></form>"
                f"<a class='btn' style='background:#0f5132;color:#fff;margin-top:0' href='{url_for('host_certificate_view', cert_id=hc['id'])}'>View / Print</a>"
                f"<a class='btn' style='background:#ffc107;color:#0f5132;margin-top:0' href='{url_for('host_certificate_download', cert_id=hc['id'])}'>Download</a></td></tr>"
            )
        html += "</tbody></table>"
    html += "</div>"

    html += "<div class='card'><h3>Submit Host Supervisor Evaluation Remark</h3><form method='POST'>"
    html += "<input type='hidden' name='action' value='submit_remark'>"
    html += (
        "<label>Student</label><select name='adm_no'>"
        + "".join(
            f"<option value='{escape(s['adm_no'])}'>{escape(s['full_name'])} ({escape(s['adm_no'])})</option>"
            for s in students
        )
        + "</select>"
    )
    html += "<label>Overall Rating</label><select name='overall_rating'><option>Excellent</option><option>Very Good</option><option selected>Good</option><option>Fair</option></select>"
    html += "<label>Recommendation</label><select name='recommendation'><option>Recommended</option><option>Needs Improvement</option></select>"
    html += "<label>Remarks *</label><textarea name='remarks' rows='3' required></textarea>"
    html += "<button type='submit'>Submit Remark</button></form></div>"

    html += "<div class='card'><h3>Recent Host Supervisor Remarks</h3>"
    if not remarks_list:
        html += "<p>No remarks submitted yet.</p>"
    else:
        html += "<table><thead><tr><th>Adm No</th><th>Date</th><th>Rating</th><th>Remarks</th></tr></thead><tbody>"
        for r in remarks_list:
            html += f"<tr><td>{escape(r['adm_no'])}</td><td>{escape(r['remark_date'])}</td><td>{escape(r['overall_rating'])}</td><td>{escape(r['remarks'])}</td></tr>"
        html += "</tbody></table>"
    html += "</div></div>"
    return html + foot()


@app.route("/host-certificate/view/<int:cert_id>")
def host_certificate_view(cert_id: int):
    if not logged_in():
        return redirect(url_for("login"))
    conn = db()
    try:
        cert_row = conn.execute("SELECT * FROM host_certificates WHERE id=?", (cert_id,)).fetchone()
        if not cert_row:
            return simple_page("Not Found", "<div class='err'>Host certificate not found.</div><a href='/dashboard'>Back</a>")
        if session.get("role") == "student" and cert_row["adm_no"] != session.get("user_id"):
            return simple_page("Access Denied", "<div class='err'>Not authorized to view this certificate.</div><a href='/portal'>Back</a>")
        st_row = conn.execute("SELECT * FROM students WHERE adm_no=?", (cert_row["adm_no"],)).fetchone()
    finally:
        conn.close()
    return Response(build_host_certificate_html(cert_row, st_row), mimetype="text/html")


@app.route("/host-certificate/download/<int:cert_id>")
def host_certificate_download(cert_id: int):
    if not logged_in():
        return redirect(url_for("login"))
    conn = db()
    try:
        cert_row = conn.execute("SELECT * FROM host_certificates WHERE id=?", (cert_id,)).fetchone()
        if not cert_row:
            return simple_page("Not Found", "<div class='err'>Host certificate not found.</div><a href='/dashboard'>Back</a>")
        if session.get("role") == "student" and cert_row["adm_no"] != session.get("user_id"):
            return simple_page("Access Denied", "<div class='err'>Not authorized to download this certificate.</div><a href='/portal'>Back</a>")
        st_row = conn.execute("SELECT * FROM students WHERE adm_no=?", (cert_row["adm_no"],)).fetchone()
    finally:
        conn.close()
    safe_adm = secure_filename(cert_row["adm_no"]) or "student"
    return Response(
        build_host_certificate_html(cert_row, st_row),
        mimetype="text/html",
        headers={"Content-Disposition": f'attachment; filename="Host_Completion_Certificate_{safe_adm}.html"'},
    )


@app.route("/certificate/view")
def certificate_view():
    if not logged_in():
        return redirect(url_for("login"))
    role = session.get("role")
    uid = session.get("user_id")
    if role == "student":
        adm_no = uid
    elif role == "admin":
        adm_no = request.args.get("adm_no", "").strip()
        if not adm_no:
            return redirect(url_for("downloads"))
    else:
        return redirect(url_for("dashboard"))
    return Response(build_completion_certificate_html(adm_no), mimetype="text/html")


@app.route("/certificate/download")
def certificate_download():
    if not logged_in():
        return redirect(url_for("login"))
    role = session.get("role")
    uid = session.get("user_id")
    if role == "student":
        adm_no = uid
    elif role == "admin":
        adm_no = request.args.get("adm_no", "").strip()
        if not adm_no:
            return redirect(url_for("downloads"))
    else:
        return redirect(url_for("dashboard"))

    cert_html = build_completion_certificate_html(adm_no)
    safe_adm = secure_filename(adm_no) or "student"
    return Response(
        cert_html,
        mimetype="text/html",
        headers={
            "Content-Disposition": f'attachment; filename="KTCM_Completion_Certificate_{safe_adm}.html"'
        },
    )


@app.route("/downloads")
def downloads():
    if not logged_in():
        return redirect(url_for("login"))

    role = session.get("role")
    uid = session.get("user_id")
    html = head("Summary & Downloads") + "<div class='container'>"
    html += render_welcome_and_roles()
    if role == "student":
        student, logs, total, verified, pending = get_student_stats(uid)
        conn = db()
        try:
            intro_letters = conn.execute(
                "SELECT * FROM introduction_letters WHERE adm_no IN ('ALL', ?) ORDER BY id DESC",
                (uid,),
            ).fetchall()
            host_certs = conn.execute(
                "SELECT * FROM host_certificates WHERE adm_no=? ORDER BY id DESC",
                (uid,),
            ).fetchall()
        finally:
            conn.close()

        html += (
            "<div class='card'><h3>Attachment Hours Summary &amp; Completion Certificate</h3>"
            f"<p><b>Student:</b> {escape(student['full_name'] if student else uid)} ({escape(uid)})</p>"
            f"<p><b>Total Logged Hours:</b> {total} | <b>Approved:</b> {verified} | <b>Pending:</b> {pending}</p>"
            f"<a class='btn' style='background:#0f5132;color:#fff' href='{url_for('certificate_download', adm_no=uid)}'>Download Completion Certificate (.html)</a>"
            f"<a class='btn' style='background:#ffc107;color:#0f5132' href='{url_for('certificate_view', adm_no=uid)}'>Open Printable Certificate (Save as PDF)</a>"
            "</div>"
        )
        html += "<div class='card'><h3>Original Introduction Letters</h3>"
        if not intro_letters:
            html += "<p>No introduction letters available yet.</p>"
        else:
            for lt in intro_letters:
                html += (
                    f"<p><b>{escape(lt['title'])}</b> ({escape(lt['original_name'] or lt['filename'])}) - "
                    f"<a href='{url_for('intro_letter_download', letter_id=lt['id'])}'>Download</a></p>"
                )
        html += "</div>"

        html += "<div class='card'><h3>Host Supervisor Completion Certificates</h3>"
        if not host_certs:
            html += "<p>No host completion certificates issued yet.</p>"
        else:
            for hc in host_certs:
                html += (
                    f"<p><b>{escape(hc['cert_ref'] or str(hc['id']))}</b> - {escape(hc['company_name'] or '')} "
                    f"(<span class='badge b-app'>{escape(hc['verified_status'] or 'Verified')}</span>) - "
                    f"<a href='{url_for('host_certificate_view', cert_id=hc['id'])}'>View</a> | "
                    f"<a href='{url_for('host_certificate_download', cert_id=hc['id'])}'>Download</a></p>"
                )
        html += "</div>"
    else:
        conn = db()
        try:
            st_count = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
            sf_count = conn.execute("SELECT COUNT(*) FROM staff").fetchone()[0]
            as_count = conn.execute("SELECT COUNT(*) FROM assignments").fetchone()[0]
            lg_count = conn.execute("SELECT COUNT(*) FROM logs").fetchone()[0]
            students_list = conn.execute(
                """
                SELECT s.adm_no, s.full_name, s.department, s.host_company,
                       COALESCE(c.clearance_status, 'In Progress') AS clr_status
                FROM students s
                LEFT JOIN student_clearance c ON s.adm_no = c.adm_no
                ORDER BY s.adm_no
                """
            ).fetchall()
        finally:
            conn.close()
        html += (
            "<div class='statgrid'>"
            f"<div class='stat'><b>{st_count}</b>Students</div>"
            f"<div class='stat'><b>{sf_count}</b>Lecturers / Staff</div>"
            f"<div class='stat'><b>{as_count}</b>Assignments</div>"
            f"<div class='stat'><b>{lg_count}</b>Log Entries</div>"
            "</div>"
        )
        if role == "admin":
            html += (
                "<div class='card'><h3>Export Full Attachment Activity Report</h3>"
                f"<a class='btn' style='background:#0f5132;color:#fff' href='{url_for('admin_report_csv')}'>Download CSV Report</a></div>"
            )
        if role == "admin" and students_list:
            html += "<div class='card'><h3>Student Completion &amp; Certificates</h3><table><thead><tr><th>Adm No</th><th>Student Name</th><th>Course &amp; Host</th><th>Clearance</th><th>Certificate</th></tr></thead><tbody>"
            for s in students_list:
                html += (
                    f"<tr><td>{escape(s['adm_no'])}</td><td>{escape(s['full_name'])}</td>"
                    f"<td>{escape(s['department'] or '-')} &middot; {escape(s['host_company'] or '-')}</td>"
                    f"<td>{escape(s['clr_status'])}</td>"
                    f"<td><a class='btn' style='background:#0f5132;color:#fff' href='{url_for('certificate_download', adm_no=s['adm_no'])}'>Download</a>"
                    f"<a class='btn' style='background:#ffc107;color:#0f5132' href='{url_for('certificate_view', adm_no=s['adm_no'])}'>View / Print</a></td></tr>"
                )
            html += "</tbody></table></div>"
    html += "</div>"
    return html + foot()


if __name__ == "__main__":
    app.run(debug=True)