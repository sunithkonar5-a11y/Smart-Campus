"""SmartCampus FastAPI application entry point."""
from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from backend.config import FRONTEND_DIR, settings
from backend.database import SessionLocal, init_db
from backend.models.academic import AcademicRecord
from backend.models.campus_info import CollegeInfo
from backend.models.complaint import Complaint, ComplaintStatus, ComplaintUpdate
from backend.models.department import Department, SystemSetting
from backend.models.event import Event
from backend.models.notice import Notice
from backend.models.notification import Notification
from backend.models.user import User, UserRole
from backend.routes import (
    academics,
    assistant,
    auth,
    campus_info,
    complaints,
    departments,
    documents,
    events,
    lms,
    notices,
    notifications,
    users,
)
from backend.security import hash_password


def _seed_database(db: Session) -> None:
    """Populate realistic initial JIS College of Engineering records only when empty."""
    if db.query(Department).count() > 0 or db.query(User).count() > 0:
        return

    depts = [
        Department(
            name="Information Technology",
            code="IT",
            hod_name="Dr. Suparna Dasgupta",
            description="Department of Information Technology focusing on software engineering, cloud systems, and AI.",
        ),
        Department(
            name="Computer Science & Engineering",
            code="CSE",
            hod_name="Dr. Bikramjit Sarkar",
            description="Department of Computer Science & Engineering covering algorithms, networks, and data systems.",
        ),
        Department(
            name="Electronics & Communication Engineering",
            code="ECE",
            hod_name="Dr. Moumita Paul",
            description="Department of Electronics & Communication Engineering specializing in VLSI, IoT, and signal processing.",
        ),
        Department(
            name="Mechanical Engineering",
            code="ME",
            hod_name="Dr. Sourav Banerjee",
            description="Department of Mechanical Engineering covering robotics, manufacturing, and thermal engineering.",
        ),
        Department(
            name="Civil Engineering",
            code="CE",
            hod_name="Dr. Debasish Ghosh",
            description="Department of Civil Engineering focused on structural design and sustainable infrastructure.",
        ),
        Department(
            name="Electrical Engineering",
            code="EE",
            hod_name=None,
            description="Department of Electrical Engineering covering power systems, machines, and control engineering.",
        ),
        Department(
            name="Computer Science & AIML",
            code="CSE-AIML",
            hod_name=None,
            description="Department of Computer Science & Engineering specializing in Artificial Intelligence and Machine Learning.",
        ),
        Department(
            name="Computer Science and Technology",
            code="CST",
            hod_name=None,
            description="Department of Computer Science and Technology focusing on computing fundamentals and software systems.",
        ),
        Department(
            name="Biomedical Engineering",
            code="BME",
            hod_name=None,
            description="Department of Biomedical Engineering bridging engineering principles with healthcare and medical technology.",
        ),
    ]
    db.add_all(depts)
    db.flush()
    it_dept, cse_dept, ece_dept = depts[0], depts[1], depts[2]

    admin_user = User(
        full_name="Dr. Debashis Sen",
        email="admin@jiscollege.ac.in",
        password_hash=hash_password("Admin@123"),
        role=UserRole.ADMIN,
        department_id=it_dept.id,
        designation="Campus Administrator",
        phone="+91 33 2582 2865",
        is_active=True,
    )
    faculty_it = User(
        full_name="Prof. Ananya Chatterjee",
        email="faculty@jiscollege.ac.in",
        password_hash=hash_password("Faculty@123"),
        role=UserRole.FACULTY,
        department_id=it_dept.id,
        designation="Associate Professor, IT",
        phone="+91 98300 41210",
        is_active=True,
    )
    faculty_cse = User(
        full_name="Prof. Rohan Bhattacharya",
        email="rohan.b@jiscollege.ac.in",
        password_hash=hash_password("Faculty@123"),
        role=UserRole.FACULTY,
        department_id=cse_dept.id,
        designation="Assistant Professor, CSE",
        phone="+91 98300 51920",
        is_active=True,
    )
    student_demo = User(
        full_name="Sunith Konar",
        email="student@jiscollege.ac.in",
        password_hash=hash_password("Student@123"),
        role=UserRole.STUDENT,
        department_id=it_dept.id,
        roll_number="JISCE-IT-2023-042",
        semester=6,
        phone="+91 98740 11223",
        is_active=True,
    )
    student_two = User(
        full_name="Suman Jana",
        email="suman.jana@jiscollege.ac.in",
        password_hash=hash_password("Student@123"),
        role=UserRole.STUDENT,
        department_id=it_dept.id,
        roll_number="JISCE-IT-2023-018",
        semester=6,
        phone="+91 98740 22334",
        is_active=True,
    )
    test_user = User(
        full_name="Test Case User",
        email="testuser@jiscollege.ac.in",
        password_hash=hash_password("Test@123"),
        role=UserRole.STUDENT,
        department_id=it_dept.id,
        roll_number="JISCE-IT-TEST-001",
        semester=6,
        phone="+91 98740 00001",
        is_active=True,
    )
    db.add_all([admin_user, faculty_it, faculty_cse, student_demo, student_two, test_user])
    db.flush()

    now = datetime.now(timezone.utc)
    today = date.today()

    notice_items = [
        Notice(
            title="Even Semester End-Examination Form Fill-Up Schedule",
            description=(
                "All undergraduate students of JIS College of Engineering are informed that the online "
                "examination form fill-up portal for the upcoming even semester opens next Monday. "
                "Students must clear pending library dues and verify subject codes with their department "
                "coordinator before final submission."
            ),
            category="Examination",
            publisher_id=admin_user.id,
            is_important=True,
            status="Published",
            published_at=now - timedelta(days=1),
        ),
        Notice(
            title="TCS & Cognizant On-Campus Placement Drive Registration",
            description=(
                "The Training and Placement Cell invites eligible 6th and 8th semester students from IT, "
                "CSE, and ECE departments to register for the upcoming pooled campus placement drive. "
                "Minimum CGPA requirement is 7.0 with no active backlogs. Resume verification closes "
                "this Friday at 5:00 PM."
            ),
            category="Placement",
            publisher_id=admin_user.id,
            is_important=True,
            status="Published",
            published_at=now - timedelta(days=2),
        ),
        Notice(
            title="IT Department Minor Project Phase-II Review",
            description=(
                "All 6th semester Information Technology project groups must submit their progress "
                "report and working prototype demonstration slides to the IT Seminar Hall by 10:00 AM "
                "on the scheduled review date. Attendance of every group member is mandatory."
            ),
            category="Department",
            publisher_id=faculty_it.id,
            department_id=it_dept.id,
            is_important=False,
            status="Published",
            published_at=now - timedelta(days=3),
        ),
        Notice(
            title="Swami Vivekananda Merit-cum-Means Scholarship Renewal",
            description=(
                "Students eligible for SVMCM scholarship renewal are advised to submit attested copies "
                "of last semester marksheets and income certificates to the Academic Section between "
                "11:00 AM and 3:30 PM on working days."
            ),
            category="Scholarship",
            publisher_id=admin_user.id,
            is_important=False,
            status="Published",
            published_at=now - timedelta(days=5),
        ),
        Notice(
            title="Library Extended Reading Hours During Assessment Week",
            description=(
                "The Central Library will remain open until 8:00 PM from Monday to Saturday during the "
                "internal assessment window. Students must carry their valid college ID card for evening entry."
            ),
            category="General",
            publisher_id=faculty_cse.id,
            is_important=False,
            status="Published",
            published_at=now - timedelta(days=7),
        ),
        Notice(
            title="Updated Operating Systems & Web Technology Lab Schedule",
            description=(
                "Practical laboratory batches for Semester 6 IT have been slightly revised to accommodate "
                "the new cloud computing workshop. Check the Academic Information page for updated timings."
            ),
            category="Academic",
            publisher_id=faculty_it.id,
            department_id=it_dept.id,
            is_important=False,
            status="Published",
            published_at=now - timedelta(days=9),
        ),
    ]
    db.add_all(notice_items)

    event_items = [
        Event(
            title="JISTech Annual Technical Fest",
            description=(
                "Flagship inter-college technical festival featuring coding sprints, robotics challenges, "
                "hardware expos, UI/UX design jams, and keynote talks by industry engineers."
            ),
            category="Technical",
            event_date=now + timedelta(days=14),
            end_date=now + timedelta(days=15),
            venue="Main Auditorium & Central Courtyard",
            organizer="JISCE Technical Society",
            is_featured=True,
            created_by_id=admin_user.id,
        ),
        Event(
            title="Cloud Native & Generative AI Workshop",
            description=(
                "Hands-on faculty-led workshop covering REST API design, container fundamentals, and "
                "responsible Gemini API integration for campus web applications."
            ),
            category="Workshop",
            event_date=now + timedelta(days=6),
            venue="IT Seminar Hall, Block B",
            organizer="Department of Information Technology",
            is_featured=True,
            created_by_id=faculty_it.id,
        ),
        Event(
            title="Smart India Internal Hackathon Screening",
            description=(
                "Team ideation and prototype evaluation round to shortlist official college teams for "
                "national-level innovation challenges."
            ),
            category="Hackathon",
            event_date=now + timedelta(days=22),
            venue="Innovation Hub, Block C",
            organizer="JISCE IIC Cell",
            is_featured=False,
            created_by_id=faculty_cse.id,
        ),
        Event(
            title="Annual Cultural Evening — Pratibha",
            description=(
                "A celebration of music, dance, drama, and fine arts organized by the Cultural Club "
                "with student performances from every department."
            ),
            category="Cultural",
            event_date=now - timedelta(days=18),
            venue="Open Air Stage",
            organizer="JISCE Cultural Club",
            is_featured=False,
            created_by_id=admin_user.id,
        ),
    ]
    db.add_all(event_items)

    academic_items = [
        AcademicRecord(
            title="Database Management Systems Mid-Semester Exam",
            category="Examination Schedule",
            description="Closed-book written assessment covering ER modeling, normalization, SQL joins, and indexing.",
            department_id=it_dept.id,
            semester=6,
            academic_year="2026-27",
            event_date=today + timedelta(days=10),
            subject_code="PCC-IT601",
            time_slot="10:30 AM - 12:30 PM",
            venue="Exam Hall B-204",
            created_by_id=faculty_it.id,
        ),
        AcademicRecord(
            title="Software Engineering Mid-Semester Exam",
            category="Examination Schedule",
            description="Covers SDLC models, requirements engineering, UML diagrams, testing, and agile estimation.",
            department_id=it_dept.id,
            semester=6,
            academic_year="2026-27",
            event_date=today + timedelta(days=12),
            subject_code="PCC-IT602",
            time_slot="10:30 AM - 12:30 PM",
            venue="Exam Hall B-206",
            created_by_id=faculty_it.id,
        ),
        AcademicRecord(
            title="Computer Networks Mid-Semester Exam",
            category="Examination Schedule",
            description="Topics include OSI/TCP-IP layers, subnetting, routing algorithms, and HTTP/TLS fundamentals.",
            department_id=cse_dept.id,
            semester=6,
            academic_year="2026-27",
            event_date=today + timedelta(days=15),
            subject_code="PCC-CS601",
            time_slot="02:00 PM - 04:00 PM",
            venue="Exam Hall A-101",
            created_by_id=faculty_cse.id,
        ),
        AcademicRecord(
            title="Spring Mid-Semester Recess",
            category="Holiday",
            description="Campus remains closed for academic classes during the scheduled mid-semester holiday break.",
            academic_year="2026-27",
            event_date=today + timedelta(days=20),
            end_date=today + timedelta(days=21),
            created_by_id=admin_user.id,
        ),
        AcademicRecord(
            title="Republic Day Observance Holiday",
            category="Holiday",
            description="Flag hoisting ceremony at 8:30 AM followed by official institutional holiday.",
            academic_year="2026-27",
            event_date=today + timedelta(days=34),
            created_by_id=admin_user.id,
        ),
        AcademicRecord(
            title="Even Semester 2026-27 Academic Calendar",
            category="Academic Calendar",
            description=(
                "Classes commenced on 12 January. Internal Assessment I completes in February, "
                "Mid-Semester evaluations in March, Practical Exams in April, and End-Semester Theory "
                "Exams begin in May."
            ),
            academic_year="2026-27",
            event_date=today + timedelta(days=4),
            created_by_id=admin_user.id,
        ),
        AcademicRecord(
            title="Semester 6 Capstone Project Synopsis Deadline",
            category="Important Date",
            description="Final approved synopsis signed by faculty mentors must be uploaded to the department portal.",
            department_id=it_dept.id,
            semester=6,
            academic_year="2026-27",
            event_date=today + timedelta(days=8),
            created_by_id=faculty_it.id,
        ),
        AcademicRecord(
            title="Semester 4 ECE Signal Processing Lab Orientation",
            category="Department Update",
            description="Updated MATLAB and DSP kit guidelines issued for all Semester 4 ECE batches.",
            department_id=ece_dept.id,
            semester=4,
            academic_year="2026-27",
            event_date=today + timedelta(days=5),
            venue="DSP Lab, Block D",
            created_by_id=admin_user.id,
        ),
    ]
    db.add_all(academic_items)

    c1 = Complaint(
        ticket_number="SC-10421A",
        title="Weak Wi-Fi signal in Block B Software Lab",
        category="Internet and Wi-Fi",
        description=(
            "Students working on cloud labs in Room B-302 experience frequent Wi-Fi drops every 10 minutes, "
            "affecting practical coursework and submissions."
        ),
        status=ComplaintStatus.IN_PROGRESS,
        priority="High",
        student_id=student_demo.id,
        assigned_to_id=faculty_it.id,
        created_at=now - timedelta(days=4),
        updated_at=now - timedelta(days=1),
    )
    c2 = Complaint(
        ticket_number="SC-10489B",
        title="Projector display flickering in Lecture Hall 204",
        category="Classroom",
        description="The ceiling-mounted HDMI projector turns green and flickers during morning lectures.",
        status=ComplaintStatus.SUBMITTED,
        priority="Normal",
        student_id=student_demo.id,
        created_at=now - timedelta(days=1),
        updated_at=now - timedelta(days=1),
    )
    c3 = Complaint(
        ticket_number="SC-10311C",
        title="Additional reference copies needed in Central Library",
        category="Library",
        description="Requesting two additional copies of the recommended Operating Systems textbook for Semester 6.",
        status=ComplaintStatus.RESOLVED,
        priority="Low",
        student_id=student_two.id,
        assigned_to_id=faculty_cse.id,
        created_at=now - timedelta(days=12),
        updated_at=now - timedelta(days=6),
    )
    db.add_all([c1, c2, c3])
    db.flush()

    db.add_all([
        ComplaintUpdate(
            complaint_id=c1.id,
            updated_by_id=student_demo.id,
            status="Submitted",
            comment="Complaint submitted regarding Wi-Fi instability in B-302.",
            created_at=now - timedelta(days=4),
        ),
        ComplaintUpdate(
            complaint_id=c1.id,
            updated_by_id=admin_user.id,
            status="Assigned",
            comment="Assigned to Prof. Ananya Chatterjee to coordinate with Network Cell.",
            created_at=now - timedelta(days=3),
        ),
        ComplaintUpdate(
            complaint_id=c1.id,
            updated_by_id=faculty_it.id,
            status="In Progress",
            comment="Network team inspected the access point; replacement router scheduled for installation.",
            created_at=now - timedelta(days=1),
        ),
        ComplaintUpdate(
            complaint_id=c2.id,
            updated_by_id=student_demo.id,
            status="Submitted",
            comment="Complaint submitted for Lecture Hall 204 projector.",
            created_at=now - timedelta(days=1),
        ),
        ComplaintUpdate(
            complaint_id=c3.id,
            updated_by_id=student_two.id,
            status="Submitted",
            comment="Requested additional textbook copies.",
            created_at=now - timedelta(days=12),
        ),
        ComplaintUpdate(
            complaint_id=c3.id,
            updated_by_id=faculty_cse.id,
            status="Resolved",
            comment="Two new copies have been procured and placed in the Reference Section.",
            created_at=now - timedelta(days=6),
        ),
    ])

    db.add_all([
        Notification(
            user_id=student_demo.id,
            title="Important Notice: Exam Form Fill-Up",
            message="Even semester examination form fill-up portal opens next Monday.",
            category="Examination",
            link="notices.html",
            is_read=False,
        ),
        Notification(
            user_id=student_demo.id,
            title="Complaint SC-10421A Updated",
            message="Status changed to In Progress: Network team inspected the access point.",
            category="Complaint",
            link=f"complaint-details.html?id={c1.id}",
            is_read=False,
        ),
        Notification(
            user_id=student_demo.id,
            title="Upcoming Workshop: Cloud Native & AI",
            message="Hands-on workshop scheduled at IT Seminar Hall, Block B.",
            category="Event",
            link="events.html",
            is_read=True,
        ),
        Notification(
            user_id=faculty_it.id,
            title="Complaint Assigned: SC-10421A",
            message="You have been assigned 'Weak Wi-Fi signal in Block B Software Lab'.",
            category="Complaint",
            link=f"complaint-details.html?id={c1.id}",
            is_read=False,
        ),
        Notification(
            user_id=admin_user.id,
            title="New Complaint: SC-10489B",
            message="Sunith Konar submitted a Classroom complaint awaiting assignment.",
            category="Complaint",
            link="complaints.html",
            is_read=False,
        ),
        Notification(
            user_id=test_user.id,
            title="Welcome, Test Case User",
            message="This demo testing account is ready to test notices, events, complaints, and AI assistant queries.",
            category="Welcome",
            link="dashboard.html",
            is_read=False,
        ),
    ])

    db.add_all([
        SystemSetting(key="institution_name", value="JIS College of Engineering", description="Display institution name"),
        SystemSetting(key="support_email", value="support@smartcampus-jis.ac.in", description="Official helpdesk email"),
        SystemSetting(key="support_phone", value="+91 33 2582 2865", description="Campus helpline phone"),
        SystemSetting(key="campus_address", value="Block A, Phase III, Kalyani, Nadia, West Bengal 741235", description="Campus location"),
        SystemSetting(key="academic_year", value="2026-27", description="Current academic session"),
        SystemSetting(key="allow_student_registration", value="true", description="Allow public student signup"),
    ])

    db.commit()


# Exact verified facts supplied by the project owner from https://www.jiscollege.ac.in
# (checked 23 December 2026). Do not add unverified facts here.
VERIFIED_COLLEGE_INFO_FACTS = [
    ("College name", "JIS College of Engineering (JISCE)"),
    ("Established", "2000, by JIS Group"),
    ("Founder", "Late Sardar Jodh Singh"),
    ("Principal", "Prof. (Dr.) Partha Sarkar"),
    ("Address", "Block A, Phase III, Kalyani, Nadia - 741235, West Bengal"),
    ("Campus", "Green campus of 17+ acres"),
    ("Autonomy", "Autonomous status from UGC in 2011"),
    ("University", "Maulana Abul Kalam Azad University of Technology (MAKAUT)"),
    ("Accreditation", "NAAC Grade A, AICTE approved, multiple NBA accredited programmes"),
    ("Ranking", "NIRF 2025, Engineering, 201-300 band"),
    ("Information centre", "033 2582 2138"),
    ("Admission cell", "9432011490, 8100192404, 8697743363, 033 2580 8640, 033 2580 8560"),
    ("Email", "info.jiscollege@jisgroup.org"),
    ("Admission email", "admission.jisce@jisgroup.org"),
    ("Website", "https://www.jiscollege.ac.in"),
    ("B.Tech (intake)", "CSE 240, CSE-AIML 120, IT 120, ECE 120, CST 60, EE 60, ME 60, Agricultural 30, Biomedical 30, Civil 30"),
    ("B.Tech lateral entry", "available in all the above branches"),
    ("M.Tech", "CSE, VLSI and Embedded Systems, Electrical Devices and Power System, Mechanical"),
    ("Other PG", "MBA, MCA"),
    ("Other UG", "BBA, BBA (Digital Marketing), BBA (Hospital Management), BCA, BCA (AIML)"),
    ("Diploma", "Electrical Engineering, Mechanical Engineering"),
    ("Highest package shown on website", "9.5 LPA"),
    ("Recruiters", "300+ top recruiters"),
    ("Fee structure", "https://www.jiscollege.ac.in/pdf/JISCE_Fee%20Structure.pdf"),
    ("Scholarships", "https://www.jiscollege.ac.in/scholarship.php"),
    ("Library", "https://www.jiscollege.ac.in/library.php"),
    ("Infrastructure", "https://www.jiscollege.ac.in/infrastructure.php"),
    ("Academic calendar", "https://www.jiscollege.ac.in/academic-calendar.php"),
]


def seed_college_info(db: Session) -> None:
    """Insert missing verified college_info rows without modifying or deleting existing data."""
    # Only insert when the college_info table is completely empty so admin edits/deletes are respected.
    if db.query(CollegeInfo).count() > 0:
        return
    for topic, details in VERIFIED_COLLEGE_INFO_FACTS:
        db.add(CollegeInfo(topic=topic, details=details))
    db.commit()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        _seed_database(db)
        seed_college_info(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="SmartCampus API",
    description="AI-Powered Campus Assistance & Management System for JIS College of Engineering",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS if settings.APP_ENV == "production" else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(departments.router)
app.include_router(notices.router)
app.include_router(events.router)
app.include_router(complaints.router)
app.include_router(academics.router)
app.include_router(documents.router)
app.include_router(notifications.router)
app.include_router(assistant.router)
app.include_router(campus_info.router)
app.include_router(lms.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": "1.0.0",
        "ai_mode": "groq_verified" if settings.GROQ_API_KEY else "verified_db_fallback",
    }


# Serve frontend assets cleanly (uploads directory is intentionally NOT mounted)
if FRONTEND_DIR.exists():
    for folder in ("css", "js", "components", "assets", "student", "faculty", "admin"):
        sub = FRONTEND_DIR / folder
        if sub.exists():
            app.mount(f"/{folder}", StaticFiles(directory=str(sub), html=True), name=folder)

    @app.get("/", include_in_schema=False)
    @app.get("/home", include_in_schema=False)
    def serve_root():
        return FileResponse(FRONTEND_DIR / "index.html")

    @app.get("/favicon.ico", include_in_schema=False)
    def serve_favicon():
        svg_path = FRONTEND_DIR / "assets" / "icons" / "favicon.svg"
        if svg_path.exists():
            return FileResponse(svg_path, media_type="image/svg+xml")
        raise HTTPException(status_code=404, detail="Favicon not found")

    @app.get("/{page_name}", include_in_schema=False)
    def serve_top_level_page(page_name: str):
        if page_name.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        candidate = (FRONTEND_DIR / page_name).resolve()
        if str(candidate).startswith(str(FRONTEND_DIR.resolve())) and candidate.is_file():
            return FileResponse(candidate)
        not_found = FRONTEND_DIR / "404.html"
        if not_found.exists():
            return FileResponse(not_found, status_code=404)
        raise HTTPException(status_code=404, detail="Page not found")


@app.exception_handler(404)
async def custom_404_handler(request: Request, exc):
    if request.url.path.startswith("/api/"):
        detail = getattr(exc, "detail", "Resource not found.")
        return JSONResponse(status_code=404, content={"detail": detail})
    not_found = FRONTEND_DIR / "404.html"
    if not_found.exists():
        return FileResponse(not_found, status_code=404)
    return JSONResponse(status_code=404, content={"detail": "Not found"})


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    if isinstance(exc, HTTPException):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    if request.url.path.startswith("/api/"):
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected server error occurred. Please try again later."},
        )
    raise exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
