"""ORM models for verified college information and sports results."""
from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


# Named helper function (instead of a lambda) that returns the current UTC time.
def get_utc_now() -> datetime:
    """Return the current date and time in UTC timezone."""
    return datetime.now(timezone.utc)


class CollegeInfo(Base):
    """Stores verified facts about JIS College of Engineering managed by admins."""

    # __tablename__ tells SQLAlchemy the exact SQL table name in the database.
    __tablename__ = "college_info"

    # Integer primary key column uniquely identifies each row in the table.
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # topic holds a short label such as "Principal" or "Address".
    # unique=True prevents accidentally storing two conflicting rows with the same topic.
    topic: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)

    # details holds the verified fact text (Text supports longer answers than String).
    details: Mapped[str] = mapped_column(Text, nullable=False)

    # updated_at records when the row was created or last edited.
    # default= sets the value on insert; onupdate= updates it automatically on edits.
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=get_utc_now,
        onupdate=get_utc_now,
        nullable=False,
    )


class SportsResult(Base):
    """Stores campus sports match results managed by admins."""

    __tablename__ = "sports_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # game stores the sport or tournament name (for example "Inter-Dept Cricket Final").
    game: Mapped[str] = mapped_column(String(150), nullable=False, index=True)

    # result stores the outcome (for example "IT Department won by 15 runs").
    result: Mapped[str] = mapped_column(Text, nullable=False)

    # match_date stores only the calendar date (year-month-day) of the match.
    match_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
