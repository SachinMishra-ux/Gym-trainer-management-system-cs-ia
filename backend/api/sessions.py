from typing import Optional
from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.client import Client
from backend.models.session import Session as SessionModel
from backend.schemas.session import SessionCreate, SessionCompleteRequest, SessionResponse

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


@router.patch(
    "/{session_id}/complete",
    response_model=SessionResponse,
    summary="Mark a session as completed",
)
def complete_session(
    session_id: int,
    payload: Optional[SessionCompleteRequest] = Body(default=None),
    db: Session = Depends(get_db),
):
    """
    Mark a scheduled (or compensation) workout session as completed.
    - Returns 404 if session does not exist.
    - Returns 400 if session is already completed or cancelled.
    """
    db_session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not db_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session with ID #{session_id} not found.",
        )

    if db_session.status == "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Session #{session_id} is already marked as completed.",
        )

    if db_session.status == "cancelled":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot complete Session #{session_id} because it is cancelled.",
        )

    db_session.status = "completed"
    if payload and payload.notes is not None and payload.notes.strip():
        db_session.notes = payload.notes.strip()

    try:
        db.commit()
        db.refresh(db_session)
        return db_session
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database commit error: {str(e)}",
        )
