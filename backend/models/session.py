from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func
from backend.database import Base


class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    date = Column(String, nullable=False)        # Format: YYYY-MM-DD
    start_time = Column(String, nullable=False)  # Format: HH:MM (24-hour)
    gym_location = Column(String, nullable=False)
    body_part = Column(String, nullable=False)
    status = Column(String, nullable=False)      # scheduled, completed, cancelled, compensation
    original_session_id = Column(Integer, ForeignKey("sessions.id", ondelete="SET NULL"), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
