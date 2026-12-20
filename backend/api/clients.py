from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.client import Client
from backend.models.session import Session as SessionModel
from backend.schemas.client import ClientCreate, ClientResponse
from backend.schemas.session import SessionResponse

router = APIRouter(prefix="/clients", tags=["Clients"])

@router.get("", response_model=List[ClientResponse], summary="List all clients")
def list_clients(active_only: bool = False, db: Session = Depends(get_db)):
    """
    Retrieve all clients from the database.
    Optionally filter to active clients only using ?active_only=true.
    """
    query = db.query(Client)
    if active_only:
        query = query.filter(Client.active == True)
    clients = query.order_by(Client.id.asc()).all()
    return clients

@router.get("/{client_id}", response_model=ClientResponse, summary="Get client details by ID")
def get_client(client_id: int, db: Session = Depends(get_db)):
    """
    Retrieve details for a specific client by ID.
    Raises 404 if client does not exist.
    """
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client with ID #{client_id} not found."
        )
    return client

@router.get("/{client_id}/sessions", response_model=List[SessionResponse], summary="Get client session history")
def get_client_sessions(client_id: int, db: Session = Depends(get_db)):
    """
    Retrieve complete chronological session history for a specific client.
    Raises 404 if client does not exist.
    """
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client with ID #{client_id} not found."
        )

    sessions = (
        db.query(SessionModel)
        .filter(SessionModel.client_id == client_id)
        .order_by(SessionModel.date.asc(), SessionModel.start_time.asc(), SessionModel.id.asc())
        .all()
    )
    return sessions

@router.post("", response_model=ClientResponse, status_code=status.HTTP_201_CREATED, summary="Create a new client")
def create_client(client_data: ClientCreate, db: Session = Depends(get_db)):
    """
    Create a new client record in the database.
    Validates that client name is provided.
    """
    cleaned_name = client_data.name.strip()
    if not cleaned_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Client name cannot be empty."
        )

    db_client = Client(
        name=cleaned_name,
        phone=client_data.phone.strip() if client_data.phone else None,
        email=client_data.email.strip() if client_data.email else None,
        active=client_data.active
    )
    
    try:
        db.add(db_client)
        db.commit()
        db.refresh(db_client)
        return db_client
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database commit error: {str(e)}"
        )
