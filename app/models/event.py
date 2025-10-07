from pydantic import BaseModel, EmailStr
from typing import List, Optional
from datetime import datetime

class Event(BaseModel):
    summary: str
    description: str
    start_time: str  # Format: YYYY-MM-DDTHH:MM:SS
    duration_minutes: int
    guests: Optional[List[EmailStr]] = []  # New: list of guest emails

class EventListRequest(BaseModel):
    end_date: str  # Format: YYYY-MM-DDTHH:MM:SS
    max_results: Optional[int] = 100  # Optional limit on number of results