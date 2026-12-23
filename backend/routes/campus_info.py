"""Admin-only CRUD API routes for college_info and sports_results."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.dependencies import require_roles
from backend.models.campus_info import CollegeInfo, SportsResult
from backend.models.user import User, UserRole
from backend.schemas.campus_info import (
    CollegeInfoCreate,
    CollegeInfoOut,
    CollegeInfoUpdate,
    SportsResultCreate,
    SportsResultOut,
    SportsResultUpdate,
)

# APIRouter groups related endpoints so main.py can attach them with app.include_router().
router = APIRouter(prefix="/api", tags=["College Info & Sports"])

# Dependency list that restricts every route below strictly to admin accounts.
require_admin = require_roles([UserRole.ADMIN])


# ---------------------------------------------------------------------------
# College Info endpoints (/api/college-info)
# ---------------------------------------------------------------------------

@router.get("/college-info", response_model=list[CollegeInfoOut])
def list_college_info(
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    """List every college_info row ordered alphabetically by topic (admin only)."""
    _unused = admin_user
    # db.query(...) builds a SQL SELECT statement; .all() executes it and returns a list.
    rows = db.query(CollegeInfo).order_by(CollegeInfo.topic.asc()).all()
    return rows


@router.post("/college-info", response_model=CollegeInfoOut, status_code=status.HTTP_201_CREATED)
def create_college_info(
    payload: CollegeInfoCreate,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    """Create a new college_info entry (admin only)."""
    _unused = admin_user
    clean_topic = payload.topic.strip()
    clean_details = payload.details.strip()

    # Check whether the same topic already exists (case-insensitive using ilike).
    existing = db.query(CollegeInfo).filter(CollegeInfo.topic.ilike(clean_topic)).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A college info entry with this topic already exists.",
        )

    item = CollegeInfo(topic=clean_topic, details=clean_details)
    # add() stages the new object, commit() writes it to SQLite, refresh() loads generated id/timestamps.
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/college-info/{item_id}", response_model=CollegeInfoOut)
def update_college_info(
    item_id: int,
    payload: CollegeInfoUpdate,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    """Edit an existing college_info entry (admin only)."""
    _unused = admin_user
    # db.get(Model, primary_key) fetches one row by its ID, or returns None if missing.
    item = db.get(CollegeInfo, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College info entry not found.")

    clean_topic = payload.topic.strip()
    clean_details = payload.details.strip()

    # Prevent renaming a topic to match a different existing row.
    duplicate = (
        db.query(CollegeInfo)
        .filter(CollegeInfo.topic.ilike(clean_topic), CollegeInfo.id != item_id)
        .first()
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Another college info entry already uses this topic.",
        )

    item.topic = clean_topic
    item.details = clean_details
    db.commit()
    db.refresh(item)
    return item


@router.delete("/college-info/{item_id}")
def delete_college_info(
    item_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    """Delete a college_info entry (admin only)."""
    _unused = admin_user
    item = db.get(CollegeInfo, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College info entry not found.")

    topic_name = item.topic
    db.delete(item)
    db.commit()
    return {"message": "Deleted college info topic: " + topic_name}


# ---------------------------------------------------------------------------
# Sports Results endpoints (/api/sports-results)
# ---------------------------------------------------------------------------

@router.get("/sports-results", response_model=list[SportsResultOut])
def list_sports_results(
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    """List every sports_results row with newest match first (admin only)."""
    _unused = admin_user
    rows = db.query(SportsResult).order_by(SportsResult.match_date.desc(), SportsResult.id.desc()).all()
    return rows


@router.post("/sports-results", response_model=SportsResultOut, status_code=status.HTTP_201_CREATED)
def create_sports_result(
    payload: SportsResultCreate,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    """Create a new sports_results entry (admin only)."""
    _unused = admin_user
    item = SportsResult(
        game=payload.game.strip(),
        result=payload.result.strip(),
        match_date=payload.match_date,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/sports-results/{item_id}", response_model=SportsResultOut)
def update_sports_result(
    item_id: int,
    payload: SportsResultUpdate,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    """Edit an existing sports_results entry (admin only)."""
    _unused = admin_user
    item = db.get(SportsResult, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sports result not found.")

    item.game = payload.game.strip()
    item.result = payload.result.strip()
    item.match_date = payload.match_date
    db.commit()
    db.refresh(item)
    return item


@router.delete("/sports-results/{item_id}")
def delete_sports_result(
    item_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    """Delete a sports_results entry (admin only)."""
    _unused = admin_user
    item = db.get(SportsResult, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sports result not found.")

    game_name = item.game
    db.delete(item)
    db.commit()
    return {"message": "Deleted sports result: " + game_name}
