import os
import requests
from typing import List, Dict, Any, Optional

BACKEND_URL = os.environ.get("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")

def check_health() -> Dict[str, Any]:
    """Check backend API health status."""
    try:
        response = requests.get(f"{BACKEND_URL}/health", timeout=3)
        if response.status_code == 200:
            return {"healthy": True, "data": response.json()}
        return {"healthy": False, "error": f"HTTP {response.status_code}"}
    except Exception as e:
        return {"healthy": False, "error": str(e)}

def get_clients(active_only: bool = False) -> List[Dict[str, Any]]:
    """Fetch clients list from FastAPI backend."""
    params = {"active_only": "true" if active_only else "false"}
    response = requests.get(f"{BACKEND_URL}/clients", params=params, timeout=5)
    response.raise_for_status()
    return response.json()

def get_client(client_id: int) -> Dict[str, Any]:
    """Fetch a single client by ID from FastAPI backend."""
    response = requests.get(f"{BACKEND_URL}/clients/{client_id}", timeout=5)
    if response.status_code == 404:
        raise ValueError(f"Client with ID #{client_id} not found.")
    response.raise_for_status()
    return response.json()

def get_client_sessions(client_id: int) -> List[Dict[str, Any]]:
    """Fetch complete chronological session history for a client from FastAPI backend."""
    response = requests.get(f"{BACKEND_URL}/clients/{client_id}/sessions", timeout=5)
    if response.status_code == 404:
        raise ValueError(f"Client with ID #{client_id} not found.")
    response.raise_for_status()
    return response.json()

def _extract_error_detail(response: requests.Response, fallback: str) -> str:
    """Parse FastAPI error responses (422 list or 4xx/5xx detail string) cleanly."""
    try:
        error_json = response.json()
        detail = error_json.get("detail", fallback)
        if isinstance(detail, list):
            messages = []
            for err in detail:
                msg = err.get("msg", "")
                if "Value error, " in msg:
                    msg = msg.replace("Value error, ", "")
                field = err.get("loc", [])[-1] if err.get("loc") else "Field"
                messages.append(f"{str(field).capitalize()}: {msg}")
            return "; ".join(messages)
        if isinstance(detail, str):
            return detail
        return str(detail)
    except Exception:
        return f"HTTP {response.status_code}: {response.text}"

def create_client(name: str, phone: Optional[str] = None, email: Optional[str] = None, active: bool = True) -> Dict[str, Any]:
    """Create a new client via FastAPI backend."""
    payload = {
        "name": name,
        "phone": phone if phone else None,
        "email": email if email else None,
        "active": active
    }
    response = requests.post(f"{BACKEND_URL}/clients", json=payload, timeout=5)
    if response.status_code != 201:
        raise ValueError(_extract_error_detail(response, "Failed to create client"))
    return response.json()

def create_session(
    client_id: int,
    date: str,
    start_time: str,
    gym_location: str,
    body_part: str,
    status: str = "scheduled",
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """Create a new workout session via FastAPI backend."""
    payload = {
        "client_id": client_id,
        "date": date,
        "start_time": start_time,
        "gym_location": gym_location,
        "body_part": body_part,
        "status": status,
        "notes": notes if notes else None,
    }
    response = requests.post(f"{BACKEND_URL}/sessions", json=payload, timeout=5)
    if response.status_code != 201:
        raise ValueError(_extract_error_detail(response, "Failed to create session"))
    return response.json()

def complete_session(session_id: int, notes: Optional[str] = None) -> Dict[str, Any]:
    """Mark a scheduled/compensation session as completed via FastAPI backend."""
    payload = {"notes": notes} if notes else None
    response = requests.patch(f"{BACKEND_URL}/sessions/{session_id}/complete", json=payload, timeout=5)
    if response.status_code != 200:
        raise ValueError(_extract_error_detail(response, f"Failed to complete session #{session_id}"))
    return response.json()
