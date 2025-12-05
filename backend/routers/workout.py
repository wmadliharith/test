from fastapi import APIRouter, Depends, HTTPException, Header
from typing import Optional
from sqlalchemy.orm import Session

from backend.db import get_db
import backend.schemas as schemas

router = APIRouter()


def get_user_id(x_user_id: Optional[str] = Header(None, alias="X-User-ID")):
    """Dependency to extract X-User-ID header."""
    if not x_user_id:
        raise HTTPException(status_code=400, detail="X-User-ID header is required")
    return x_user_id


@router.get("/")
def root():
    """Root endpoint for workout router."""
    return {"message": "Workout API", "endpoints": ["/sessions", "/history"]}


@router.post("/sessions")
def create_workout_session(
    session: schemas.WorkoutSessionCreate,
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db)
):
    """
    POST /workout/sessions
    Create a new workout session
    """
    # Override user_id from header
    session.user_id = user_id
    # TODO: Implement workout session creation logic
    return {"message": "Workout session creation endpoint - to be implemented", "user_id": user_id}


@router.get("/sessions")
def get_workout_sessions(
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db)
):
    """
    GET /workout/sessions
    Get all workout sessions for user
    """
    # TODO: Implement workout session retrieval logic
    return {"sessions": [], "user_id": user_id}


@router.post("/history")
def create_workout_history(
    history: schemas.WorkoutHistoryCreate,
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db)
):
    """
    POST /workout/history
    Log a completed workout
    """
    # Override user_id from header
    history.user_id = user_id
    # TODO: Implement workout history creation logic
    return {"message": "Workout history creation endpoint - to be implemented", "user_id": user_id}


@router.get("/history")
def get_workout_history(
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db)
):
    """
    GET /workout/history
    Get workout history for user
    """
    # TODO: Implement workout history retrieval logic
    return {"history": [], "user_id": user_id}