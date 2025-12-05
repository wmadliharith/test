from fastapi import APIRouter, Depends, HTTPException, Header
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import Column, Integer, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.db import get_db, Base
import backend.schemas as schemas

router = APIRouter()


def get_user_id(x_user_id: Optional[str] = Header(None, alias="X-User-ID")):
    """Dependency to extract X-User-ID header."""
    if not x_user_id:
        raise HTTPException(status_code=400, detail="X-User-ID header is required")
    return x_user_id


class UserSettings(Base):
    __tablename__ = "user_settings"

    user_id: Mapped[str] = mapped_column(primary_key=True, index=True)
    age: Mapped[int] = mapped_column()
    sex: Mapped[str] = mapped_column()
    height_cm: Mapped[float] = mapped_column()
    weight_kg: Mapped[float] = mapped_column()
    goal: Mapped[str] = mapped_column()
    activity_level: Mapped[Optional[str]] = mapped_column(default="moderate")
    experience_level: Mapped[Optional[str]] = mapped_column(default="beginner")
    training_style: Mapped[Optional[str]] = mapped_column(default=None)
    days_per_week: Mapped[Optional[int]] = mapped_column(default=None)
    hours_per_day: Mapped[Optional[float]] = mapped_column(default=None)
    preferred_time_of_day: Mapped[Optional[str]] = mapped_column(default=None)
    weekly_training_minutes: Mapped[Optional[int]] = mapped_column(default=None)
    bmr: Mapped[Optional[float]] = mapped_column(default=None)
    daily_calorie_goal: Mapped[Optional[float]] = mapped_column(default=None)


def calculate_bmr(sex: str, age: int, height: float, weight: float) -> float:
    """Calculate Basal Metabolic Rate using Mifflin-St Jeor equation."""
    if sex.lower() == 'female':
        return 10 * weight + 6.25 * height - 5 * age - 161
    return 10 * weight + 6.25 * height - 5 * age + 5


def adjust_calories_for_goal(bmr: float, goal: str) -> float:
    """Adjust calories based on goal."""
    if goal == 'lose':
        return bmr - 300
    elif goal == 'gain':
        return bmr + 300
    return bmr


@router.post("/", response_model=schemas.UserConfigResponse)
def create_user_settings(
    config_data: dict,
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db)
):
    """Create or update user settings. Accepts full payload including training preferences."""
    # Extract core config fields
    config = schemas.UserConfigCreate(
        user_id=user_id,
        age=config_data.get('age'),
        sex=config_data.get('sex'),
        height_cm=config_data.get('height_cm'),
        weight_kg=config_data.get('weight_kg'),
        goal=config_data.get('goal'),
        activity_level=config_data.get('activity_level', 'moderate'),
        experience_level=config_data.get('experience_level', 'beginner')
    )
    
    # Calculate BMR and calorie goal
    bmr = calculate_bmr(config.sex, config.age, config.height_cm, config.weight_kg)
    calorie_goal = adjust_calories_for_goal(bmr, config.goal)
    
    # Check if user exists
    existing = db.query(UserSettings).filter_by(user_id=user_id).first()
    
    if existing:
        # Update existing
        for key, value in config.dict().items():
            setattr(existing, key, value)
        existing.bmr = bmr
        existing.daily_calorie_goal = calorie_goal
        # Update training preferences if provided
        if 'training_style' in config_data:
            existing.training_style = config_data.get('training_style')
        if 'days_per_week' in config_data:
            existing.days_per_week = config_data.get('days_per_week')
        if 'hours_per_day' in config_data:
            existing.hours_per_day = config_data.get('hours_per_day')
        if 'preferred_time_of_day' in config_data:
            existing.preferred_time_of_day = config_data.get('preferred_time_of_day')
        if 'weekly_training_minutes' in config_data:
            existing.weekly_training_minutes = config_data.get('weekly_training_minutes')
    else:
        # Create new
        settings_dict = config.dict()
        settings_dict['bmr'] = bmr
        settings_dict['daily_calorie_goal'] = calorie_goal
        # Add training preferences if provided
        settings_dict['training_style'] = config_data.get('training_style')
        settings_dict['days_per_week'] = config_data.get('days_per_week')
        settings_dict['hours_per_day'] = config_data.get('hours_per_day')
        settings_dict['preferred_time_of_day'] = config_data.get('preferred_time_of_day')
        settings_dict['weekly_training_minutes'] = config_data.get('weekly_training_minutes')
        existing = UserSettings(**settings_dict)
        db.add(existing)
    
    db.commit()
    db.refresh(existing)
    
    return {
        "user_id": existing.user_id,
        "age": existing.age,
        "sex": existing.sex,
        "height_cm": existing.height_cm,
        "weight_kg": existing.weight_kg,
        "goal": existing.goal,
        "activity_level": existing.activity_level,
        "experience_level": existing.experience_level
    }


@router.put("/", response_model=schemas.UserConfigResponse)
def update_user_settings(
    config_data: dict,
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db)
):
    """Update user settings. Accepts full payload including training preferences."""
    existing = db.query(UserSettings).filter_by(user_id=user_id).first()
    
    if not existing:
        raise HTTPException(status_code=404, detail="User settings not found")
    
    # Update core config fields
    config = schemas.SettingsUpdate(**{k: v for k, v in config_data.items() if k in ['age', 'sex', 'height_cm', 'weight_kg', 'goal', 'activity_level', 'experience_level']})
    update_data = config.dict(exclude_unset=True)
    
    # Recalculate BMR and calorie goal if relevant fields changed
    needs_recalc = any(key in config_data for key in ['sex', 'age', 'height_cm', 'weight_kg', 'goal'])
    
    if needs_recalc:
        sex = config_data.get('sex', existing.sex)
        age = config_data.get('age', existing.age)
        height = config_data.get('height_cm', existing.height_cm)
        weight = config_data.get('weight_kg', existing.weight_kg)
        goal = config_data.get('goal', existing.goal)
        
        bmr = calculate_bmr(sex, age, height, weight)
        calorie_goal = adjust_calories_for_goal(bmr, goal)
        update_data['bmr'] = bmr
        update_data['daily_calorie_goal'] = calorie_goal
    
    # Update core fields
    for key, value in update_data.items():
        setattr(existing, key, value)
    
    # Update training preferences if provided
    if 'training_style' in config_data:
        existing.training_style = config_data.get('training_style')
    if 'days_per_week' in config_data:
        existing.days_per_week = config_data.get('days_per_week')
    if 'hours_per_day' in config_data:
        existing.hours_per_day = config_data.get('hours_per_day')
    if 'preferred_time_of_day' in config_data:
        existing.preferred_time_of_day = config_data.get('preferred_time_of_day')
    if 'weekly_training_minutes' in config_data:
        existing.weekly_training_minutes = config_data.get('weekly_training_minutes')
    
    db.commit()
    db.refresh(existing)
    
    return {
        "user_id": existing.user_id,
        "age": existing.age,
        "sex": existing.sex,
        "height_cm": existing.height_cm,
        "weight_kg": existing.weight_kg,
        "goal": existing.goal,
        "activity_level": existing.activity_level,
        "experience_level": existing.experience_level
    }


@router.get("/", response_model=schemas.UserConfigResponse)
def get_user_settings(
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db)
):
    """Get user settings."""
    settings = db.query(UserSettings).filter_by(user_id=user_id).first()
    
    if not settings:
        raise HTTPException(status_code=404, detail="User settings not found")
    
    return {
        "user_id": settings.user_id,
        "age": settings.age,
        "sex": settings.sex,
        "height_cm": settings.height_cm,
        "weight_kg": settings.weight_kg,
        "goal": settings.goal,
        "activity_level": settings.activity_level,
        "experience_level": settings.experience_level
    }

