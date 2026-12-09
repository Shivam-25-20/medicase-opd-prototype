from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class VitalsIn(BaseModel):
    systolic_bp: Optional[int] = Field(default=None, ge=50, le=280)
    diastolic_bp: Optional[int] = Field(default=None, ge=30, le=180)
    pulse_bpm: Optional[int] = Field(default=None, ge=25, le=240)
    temperature_f: Optional[float] = Field(default=None, ge=90.0, le=110.0)
    spo2_pct: Optional[int] = Field(default=None, ge=50, le=100)
    weight_kg: Optional[float] = Field(default=None, ge=1.0, le=350.0)
    height_cm: Optional[float] = Field(default=None, ge=30.0, le=250.0)
    respiratory_rate: Optional[int] = Field(default=None, ge=6, le=60)
    clinical_note: Optional[str] = Field(default=None, max_length=500)


class VitalsOut(VitalsIn):
    id: int
    appointment_id: int
    recorded_by_name: str
    recorded_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
