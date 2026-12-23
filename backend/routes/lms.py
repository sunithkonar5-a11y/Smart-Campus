"""REST APIs for courses, enrollments, timetable, attendance, results, and library books."""
from datetime import date
from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.dependencies import get_current_user, require_roles
from backend.models.department import Department
from backend.models.lms import (
    Attendance,
    Book,
    BookIssue,
    Course,
    DATA_SOURCE_SYNTHETIC_DEMO,
    DATA_SOURCE_VERIFIED_COLLEGE,
    DATA_SOURCE_VERIFIED_OPERATIONAL,
    Enrollment,
    Result,
    TimetableSlot,
)
from backend.models.user import User, UserRole
from backend.schemas.lms import (
    AttendanceCreate,
    BookCreate,
    BookIssueCreate,
    BookUpdate,
    CourseCreate,
    CourseUpdate,
    EnrollmentCreate,
    ResultUpsert,
    TimetableCreate,
    TimetableUpdate,
)

router = APIRouter(prefix="/api", tags=["Academics & Library"])

ALLOWED_DATA_SOURCES = {
    DATA_SOURCE_VERIFIED_COLLEGE,
    DATA_SOURCE_VERIFIED_OPERATIONAL,
    DATA_SOURCE_SYNTHETIC_DEMO,
}

require_admin = require_roles([UserRole.ADMIN])
require_faculty_or_admin = require_roles([UserRole.FACULTY, UserRole.ADMIN])


def _clean_data_source(raw_value: str) -> str:
    """Validate provenance tags so data_source always stays within the 3 allowed labels."""
    val = raw_value.strip().lower()
    if val in ALLOWED_DATA_SOURCES:
        return val
    return DATA_SOURCE_VERIFIED_OPERATIONAL


def _serialize_course(course: Course) -> Dict:
    return {
        "id": course.id,
        "department_id": course.department_id,
        "department_name": course.department.name if course.department else "",
        "department_code": course.department.code if course.department else "",
        "faculty_id": course.faculty_id,
        "faculty_name": course.faculty.full_name if course.faculty else "Unassigned",
        "code": course.code,
        "title": course.title,
        "semester": course.semester,
        "credits": course.credits,
        "data_source": course.data_source,
        "is_active": course.is_active,
        "created_at": course.created_at,
    }


def _serialize_timetable(slot: TimetableSlot) -> Dict:
    course = slot.course
    return {
        "id": slot.id,
        "course_id": slot.course_id,
        "course_code": course.code if course else "",
        "course_title": course.title if course else "",
        "faculty_name": course.faculty.full_name if (course and course.faculty) else "Unassigned",
        "day_of_week": slot.day_of_week,
        "start_time": slot.start_time,
        "end_time": slot.end_time,
        "room": slot.room,
        "data_source": slot.data_source,
        "is_active": slot.is_active,
    }


def _serialize_book(db: Session, book: Book) -> Dict:
    issued_count = (
        db.query(BookIssue)
        .filter(BookIssue.book_id == book.id, BookIssue.return_date.is_(None))
        .count()
    )
    available = max(0, book.total_copies - issued_count)
    return {
        "id": book.id,
        "title": book.title,
        "author": book.author,
        "category": book.category,
        "total_copies": book.total_copies,
        "issued_copies": issued_count,
        "available_copies": available,
        "data_source": book.data_source,
        "is_active": book.is_active,
        "created_at": book.created_at,
    }


def calculate_attendance_summary(db: Session, student_id: int) -> Dict:
    """Compute exact attendance counts and percentage in Python (never by the LLM)."""
    rows = db.query(Attendance).filter(Attendance.student_id == student_id).all()
    if not rows:
        return {"overall_percentage": None, "total_classes": 0, "present": 0, "late": 0, "absent": 0, "courses": []}

    by_course: Dict[int, Dict] = {}
    total_present = 0
    total_late = 0
    total_absent = 0

    for row in rows:
        cid = row.course_id
        if cid not in by_course:
            course = row.course
            by_course[cid] = {
                "course_id": cid,
                "course_code": course.code if course else "",
                "course_title": course.title if course else "",
                "present": 0,
                "late": 0,
                "absent": 0,
                "data_source": row.data_source,
            }
        if row.status == "Present":
            by_course[cid]["present"] += 1
            total_present += 1
        elif row.status == "Late":
            by_course[cid]["late"] += 1
            total_late += 1
        else:
            by_course[cid]["absent"] += 1
            total_absent += 1

    course_list: List[Dict] = []
    for entry in by_course.values():
        total = entry["present"] + entry["late"] + entry["absent"]
        attended = entry["present"] + entry["late"]
        entry["total_classes"] = total
        entry["percentage"] = round((attended / total) * 100.0, 2) if total > 0 else 0.0
        course_list.append(entry)

    grand_total = total_present + total_late + total_absent
    overall_pct = round(((total_present + total_late) / grand_total) * 100.0, 2) if grand_total > 0 else 0.0
    return {
        "overall_percentage": overall_pct,
        "total_classes": grand_total,
        "present": total_present,
        "late": total_late,
        "absent": total_absent,
        "courses": course_list,
    }


# ---------------------------------------------------------------------------
# Courses
# ---------------------------------------------------------------------------

@router.get("/courses")
def list_courses(
    include_inactive: bool = Query(default=False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Course)
    if not (include_inactive and current_user.role == UserRole.ADMIN):
        query = query.filter(Course.is_active.is_(True))
    courses = query.order_by(Course.semester.asc(), Course.code.asc()).all()
    return [_serialize_course(c) for c in courses]


@router.post("/courses", status_code=status.HTTP_201_CREATED)
def create_course(
    payload: CourseCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    if not db.get(Department, payload.department_id):
        raise HTTPException(status_code=404, detail="Department not found.")
    if payload.faculty_id is not None:
        fac = db.get(User, payload.faculty_id)
        if not fac or fac.role not in (UserRole.FACULTY, UserRole.ADMIN):
            raise HTTPException(status_code=400, detail="Assigned faculty user not found.")
    code_clean = payload.code.strip().upper()
    if db.query(Course).filter(Course.code == code_clean).first():
        raise HTTPException(status_code=409, detail="Course code already exists.")

    course = Course(
        department_id=payload.department_id,
        faculty_id=payload.faculty_id,
        code=code_clean,
        title=payload.title.strip(),
        semester=payload.semester,
        credits=payload.credits,
        data_source=_clean_data_source(payload.data_source),
        is_active=True,
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return _serialize_course(course)


@router.patch("/courses/{course_id}")
def update_course(
    course_id: int,
    payload: CourseUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    if payload.department_id is not None:
        if not db.get(Department, payload.department_id):
            raise HTTPException(status_code=404, detail="Department not found.")
        course.department_id = payload.department_id
    if payload.faculty_id is not None:
        fac = db.get(User, payload.faculty_id)
        if not fac or fac.role not in (UserRole.FACULTY, UserRole.ADMIN):
            raise HTTPException(status_code=400, detail="Assigned faculty user not found.")
        course.faculty_id = payload.faculty_id
    if payload.code is not None:
        course.code = payload.code.strip().upper()
    if payload.title is not None:
        course.title = payload.title.strip()
    if payload.semester is not None:
        course.semester = payload.semester
    if payload.credits is not None:
        course.credits = payload.credits
    if payload.is_active is not None:
        course.is_active = payload.is_active
    if payload.data_source is not None:
        course.data_source = _clean_data_source(payload.data_source)
    db.commit()
    db.refresh(course)
    return _serialize_course(course)


@router.delete("/courses/{course_id}")
def deactivate_course(
    course_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    course.is_active = False
    db.commit()
    return {"message": f"Course {course.code} deactivated."}


# ---------------------------------------------------------------------------
# Enrollments
# ---------------------------------------------------------------------------

@router.post("/enrollments", status_code=status.HTTP_201_CREATED)
def enroll_student(
    payload: EnrollmentCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    student = db.get(User, payload.student_id)
    course = db.get(Course, payload.course_id)
    if not student or student.role != UserRole.STUDENT:
        raise HTTPException(status_code=404, detail="Student account not found.")
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    existing = (
        db.query(Enrollment)
        .filter(Enrollment.student_id == student.id, Enrollment.course_id == course.id)
        .first()
    )
    if existing:
        return {"id": existing.id, "message": "Student already enrolled."}
    enrollment = Enrollment(
        student_id=student.id,
        course_id=course.id,
        data_source=_clean_data_source(payload.data_source),
    )
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return {"id": enrollment.id, "student_id": student.id, "course_id": course.id, "data_source": enrollment.data_source}


# ---------------------------------------------------------------------------
# Timetable
# ---------------------------------------------------------------------------

@router.get("/timetable")
def list_timetable(
    include_inactive: bool = Query(default=False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(TimetableSlot)
    if not (include_inactive and current_user.role == UserRole.ADMIN):
        query = query.filter(TimetableSlot.is_active.is_(True))

    if current_user.role == UserRole.STUDENT:
        enrolled_ids = [
            e.course_id for e in db.query(Enrollment).filter(Enrollment.student_id == current_user.id).all()
        ]
        if not enrolled_ids:
            return []
        query = query.filter(TimetableSlot.course_id.in_(enrolled_ids))
    elif current_user.role == UserRole.FACULTY:
        taught_ids = [c.id for c in db.query(Course).filter(Course.faculty_id == current_user.id).all()]
        if not taught_ids:
            return []
        query = query.filter(TimetableSlot.course_id.in_(taught_ids))

    slots = query.order_by(TimetableSlot.day_of_week.asc(), TimetableSlot.start_time.asc()).all()
    return [_serialize_timetable(s) for s in slots]


@router.post("/timetable", status_code=status.HTTP_201_CREATED)
def create_timetable_slot(
    payload: TimetableCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    if not db.get(Course, payload.course_id):
        raise HTTPException(status_code=404, detail="Course not found.")
    slot = TimetableSlot(
        course_id=payload.course_id,
        day_of_week=payload.day_of_week.strip().title(),
        start_time=payload.start_time.strip(),
        end_time=payload.end_time.strip(),
        room=payload.room.strip(),
        data_source=_clean_data_source(payload.data_source),
        is_active=True,
    )
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return _serialize_timetable(slot)


@router.patch("/timetable/{slot_id}")
def update_timetable_slot(
    slot_id: int,
    payload: TimetableUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    slot = db.get(TimetableSlot, slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Timetable slot not found.")
    if payload.course_id is not None:
        if not db.get(Course, payload.course_id):
            raise HTTPException(status_code=404, detail="Course not found.")
        slot.course_id = payload.course_id
    if payload.day_of_week is not None:
        slot.day_of_week = payload.day_of_week.strip().title()
    if payload.start_time is not None:
        slot.start_time = payload.start_time.strip()
    if payload.end_time is not None:
        slot.end_time = payload.end_time.strip()
    if payload.room is not None:
        slot.room = payload.room.strip()
    if payload.is_active is not None:
        slot.is_active = payload.is_active
    if payload.data_source is not None:
        slot.data_source = _clean_data_source(payload.data_source)
    db.commit()
    db.refresh(slot)
    return _serialize_timetable(slot)


@router.delete("/timetable/{slot_id}")
def deactivate_timetable_slot(
    slot_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    slot = db.get(TimetableSlot, slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Timetable slot not found.")
    slot.is_active = False
    db.commit()
    return {"message": "Timetable slot deactivated."}


# ---------------------------------------------------------------------------
# Attendance (Strictly authorized)
# ---------------------------------------------------------------------------

@router.get("/attendance/summary")
def get_my_attendance_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != UserRole.STUDENT:
        raise HTTPException(status_code=403, detail="Personal attendance summary is available to students.")
    return calculate_attendance_summary(db, current_user.id)


@router.post("/attendance", status_code=status.HTTP_201_CREATED)
def record_attendance(
    payload: AttendanceCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_faculty_or_admin),
):
    course = db.get(Course, payload.course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    if actor.role == UserRole.FACULTY and course.faculty_id != actor.id:
        raise HTTPException(status_code=403, detail="Faculty can only mark attendance for courses they teach.")

    existing = (
        db.query(Attendance)
        .filter(
            Attendance.student_id == payload.student_id,
            Attendance.course_id == payload.course_id,
            Attendance.class_date == payload.class_date,
        )
        .first()
    )
    if existing:
        existing.status = payload.status
        existing.data_source = _clean_data_source(payload.data_source)
        db.commit()
        db.refresh(existing)
        return {"id": existing.id, "status": existing.status, "data_source": existing.data_source}

    row = Attendance(
        student_id=payload.student_id,
        course_id=payload.course_id,
        class_date=payload.class_date,
        status=payload.status,
        data_source=_clean_data_source(payload.data_source),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "status": row.status, "data_source": row.data_source}


# ---------------------------------------------------------------------------
# Examination Results (Strictly authorized)
# ---------------------------------------------------------------------------

@router.get("/results")
def list_results(
    course_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Result)
    if current_user.role == UserRole.STUDENT:
        query = query.filter(Result.student_id == current_user.id)
    elif current_user.role == UserRole.FACULTY:
        taught_ids = [c.id for c in db.query(Course).filter(Course.faculty_id == current_user.id).all()]
        if not taught_ids:
            return []
        query = query.filter(Result.course_id.in_(taught_ids))

    if course_id is not None:
        query = query.filter(Result.course_id == course_id)

    rows = query.all()
    output = []
    for r in rows:
        course = r.course
        total = r.internal_marks + r.exam_marks
        output.append({
            "id": r.id,
            "student_id": r.student_id,
            "course_id": r.course_id,
            "course_code": course.code if course else "",
            "course_title": course.title if course else "",
            "internal_marks": r.internal_marks,
            "exam_marks": r.exam_marks,
            "total_marks": total,
            "data_source": r.data_source,
        })
    return output


@router.post("/results", status_code=status.HTTP_201_CREATED)
def upsert_result(
    payload: ResultUpsert,
    db: Session = Depends(get_db),
    actor: User = Depends(require_faculty_or_admin),
):
    course = db.get(Course, payload.course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    if actor.role == UserRole.FACULTY and course.faculty_id != actor.id:
        raise HTTPException(status_code=403, detail="Faculty can only enter marks for courses they teach.")

    existing = (
        db.query(Result)
        .filter(Result.student_id == payload.student_id, Result.course_id == payload.course_id)
        .first()
    )
    if existing:
        existing.internal_marks = payload.internal_marks
        existing.exam_marks = payload.exam_marks
        existing.data_source = _clean_data_source(payload.data_source)
        db.commit()
        db.refresh(existing)
        return {"id": existing.id, "total_marks": existing.internal_marks + existing.exam_marks}

    row = Result(
        student_id=payload.student_id,
        course_id=payload.course_id,
        internal_marks=payload.internal_marks,
        exam_marks=payload.exam_marks,
        data_source=_clean_data_source(payload.data_source),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "total_marks": row.internal_marks + row.exam_marks}


# ---------------------------------------------------------------------------
# Library Books & Issues
# ---------------------------------------------------------------------------

@router.get("/books")
def list_books(
    include_inactive: bool = Query(default=False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Book)
    if not (include_inactive and current_user.role == UserRole.ADMIN):
        query = query.filter(Book.is_active.is_(True))
    books = query.order_by(Book.title.asc()).all()
    return [_serialize_book(db, b) for b in books]


@router.post("/books", status_code=status.HTTP_201_CREATED)
def create_book(
    payload: BookCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    book = Book(
        title=payload.title.strip(),
        author=payload.author.strip(),
        category=payload.category.strip() or "General",
        total_copies=payload.total_copies,
        data_source=_clean_data_source(payload.data_source),
        is_active=True,
    )
    db.add(book)
    db.commit()
    db.refresh(book)
    return _serialize_book(db, book)


@router.patch("/books/{book_id}")
def update_book(
    book_id: int,
    payload: BookUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    book = db.get(Book, book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found.")
    if payload.title is not None:
        book.title = payload.title.strip()
    if payload.author is not None:
        book.author = payload.author.strip()
    if payload.category is not None:
        book.category = payload.category.strip()
    if payload.total_copies is not None:
        book.total_copies = payload.total_copies
    if payload.is_active is not None:
        book.is_active = payload.is_active
    if payload.data_source is not None:
        book.data_source = _clean_data_source(payload.data_source)
    db.commit()
    db.refresh(book)
    return _serialize_book(db, book)


@router.delete("/books/{book_id}")
def deactivate_book(
    book_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    book = db.get(Book, book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found.")
    book.is_active = False
    db.commit()
    return {"message": f"Book '{book.title}' deactivated."}


@router.get("/book-issues")
def list_book_issues(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(BookIssue)
    if current_user.role == UserRole.STUDENT:
        query = query.filter(BookIssue.student_id == current_user.id)
    elif current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Only students (own issues) and admins may view book issues.")

    issues = query.order_by(BookIssue.due_date.asc()).all()
    output = []
    for issue in issues:
        output.append({
            "id": issue.id,
            "book_id": issue.book_id,
            "book_title": issue.book.title if issue.book else "",
            "student_id": issue.student_id,
            "student_name": issue.student.full_name if issue.student else "",
            "issue_date": issue.issue_date,
            "due_date": issue.due_date,
            "return_date": issue.return_date,
            "data_source": issue.data_source,
        })
    return output


@router.post("/book-issues", status_code=status.HTTP_201_CREATED)
def issue_book(
    payload: BookIssueCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    book = db.get(Book, payload.book_id)
    if not book or not book.is_active:
        raise HTTPException(status_code=404, detail="Book not found or inactive.")
    student = db.get(User, payload.student_id)
    if not student or student.role != UserRole.STUDENT:
        raise HTTPException(status_code=404, detail="Student account not found.")

    active_issues = (
        db.query(BookIssue)
        .filter(BookIssue.book_id == book.id, BookIssue.return_date.is_(None))
        .count()
    )
    if active_issues >= book.total_copies:
        raise HTTPException(status_code=409, detail="No copies of this book are currently available.")

    issue = BookIssue(
        book_id=book.id,
        student_id=student.id,
        issue_date=payload.issue_date,
        due_date=payload.due_date,
        data_source=_clean_data_source(payload.data_source),
    )
    db.add(issue)
    db.commit()
    db.refresh(issue)
    return {"id": issue.id, "book_title": book.title, "due_date": issue.due_date}


@router.patch("/book-issues/{issue_id}/return")
def return_book(
    issue_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    issue = db.get(BookIssue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Book issue record not found.")
    issue.return_date = date.today()
    db.commit()
    return {"id": issue.id, "return_date": issue.return_date, "message": "Book marked as returned."}
