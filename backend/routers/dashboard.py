from fastapi import APIRouter, Depends, HTTPException, Header
from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime

from backend.db import get_db
from backend.routers.settings import UserSettings
from backend.core.nutrition_logic import get_daily_summary, get_weight_projection
import backend.schemas as schemas

router = APIRouter()


def get_user_id(x_user_id: Optional[str] = Header(None, alias="X-User-ID")):
    """Dependency to extract X-User-ID header."""
    if not x_user_id:
        raise HTTPException(status_code=400, detail="X-User-ID header is required")
    return x_user_id


@router.get("/daily-message")
def get_daily_message(
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db)
):
    """Get daily motivational message and challenge."""
    # Get user settings to personalize message
    settings = db.query(UserSettings).filter_by(user_id=user_id).first()
    
    # Placeholder quotes - in production, these could come from Claude API
    quotes = [
        "Small, consistent choices shape the future version of you more than any single big day.",
        "Progress is progress, no matter how small.",
        "Your body can do it. It's your mind you need to convince.",
        "The only bad workout is the one that didn't happen.",
        "Strength doesn't come from what you can do. It comes from overcoming the things you once thought you couldn't."
    ]
    
    import random
    quote = random.choice(quotes)
    
    # Generate challenge based on user goal
    if settings:
        goal = settings.goal
        if goal == 'lose':
            challenge = f"Today's nutritional challenge: Add 20g of protein across your meals and 2 extra cups of water to support your weight loss journey."
        elif goal == 'gain':
            challenge = f"Today's nutritional challenge: Add 300-500 calories through healthy snacks and ensure you're hitting your protein target of {settings.daily_calorie_goal * 0.15:.0f}g."
        else:
            challenge = f"Today's nutritional challenge: Maintain balance by adding 20g of protein across your meals and 2 extra cups of water."
    else:
        challenge = "Today's nutritional challenge: Add 20g of protein across your meals and 2 extra cups of water."
    
    return {
        "quote": quote,
        "challenge": challenge
    }


@router.get("/projection")
def get_projection(
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db)
):
    """Get weight projection for user."""
    settings = db.query(UserSettings).filter_by(user_id=user_id).first()
    
    if not settings:
        raise HTTPException(status_code=404, detail="User settings not found")
    
    # Get weight projection (placeholder implementation)
    projection = get_weight_projection(user_id)
    
    # If no projection available, calculate simple estimate based on goal
    if not projection.get('one_month'):
        current_weight = settings.weight_kg
        if settings.goal == 'lose':
            # Estimate 0.5-1kg per month loss
            estimated = current_weight - 0.75
        elif settings.goal == 'gain':
            # Estimate 0.5-1kg per month gain
            estimated = current_weight + 0.75
        else:
            estimated = current_weight
        
        projection['one_month'] = round(estimated, 1)
        projection['two_weeks'] = round(current_weight + (estimated - current_weight) * 0.5, 1)
        projection['three_months'] = round(current_weight + (estimated - current_weight) * 3, 1)
    
    return {
        "two_weeks": projection.get('two_weeks'),
        "one_month": projection.get('one_month'),
        "three_months": projection.get('three_months')
    }

