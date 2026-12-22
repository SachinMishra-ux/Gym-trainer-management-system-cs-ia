from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.client import Client
from backend.models.session import Session as SessionModel
from backend.schemas.session import SessionCreate, SessionResponse

router = APIRouter(prefix="/sessions", tags=["Sessions"])


@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED, summary="Create a workout session")
def create_session(session_data: SessionCreate, db: Session = Depends(get_db)):
    """
    Create a new scheduled or completed session record for an existing client.
    - Returns 404 if the referenced client does not exist.
    - Returns 409 if another non-cancelled session is already booked at the same date and start time.
    """
    client = db.query(Client).filter(Client.id == session_data.client_id).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client with ID #{session_data.client_id} not found."
        )

    conflict = (
        db.query(SessionModel)
        .filter(
            SessionModel.date == session_data.date,
            SessionModel.start_time == session_data.start_time,
            SessionModel.status != "cancelled",
        )
        .first()
    )
    if conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Scheduling conflict: Session #{conflict.id} is already booked on "
                f"{session_data.date} at {session_data.start_time} ({conflict.gym_location})."
            ),
        )

    db_session = SessionModel(
        client_id=session_data.client_id,
        date=session_data.date,
        start_time=session_data.start_time,
        gym_location=session_data.gym_location,
        body_part=session_data.body_part,
        status=session_data.status,
        original_session_id=None,
        notes=session_data.notes.strip() if session_data.notes and session_data.notes.strip() else None,
    )

    try:
        db.add(db_session)
        db.commit()
        db.refresh(db_session)
        return db_session
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database commit error: {str(e)}",
        )
