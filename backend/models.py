# models.py
from pydantic import BaseModel, EmailStr, Field, field_validator, ValidationError
from typing import Optional, List
from datetime import datetime

# --- Users ---
class UserCreate(BaseModel):
    email: EmailStr
    full_name: str
    password: str
    role: Optional[str] = "student"  # default student

    @field_validator("email")
    @classmethod
    def check_student_domain(cls, v: EmailStr, info):
        role = info.data.get("role", "student")
        if role == "student" and not str(v).endswith("@msugensan.edu.ph"):
            raise ValueError("Student email must be @msugensan.edu.ph")
        return v

class UserOut(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

# --- Equipment ---
class EquipmentCreate(BaseModel):
    name: str
    description: Optional[str] = ""
    category: Optional[str] = ""
    total_count: int = Field(..., ge=0)
    price_php: float = Field(..., ge=0)  # input as PHP
    status: str = "good"

class EquipmentUpdate(BaseModel):
    name: Optional[str]
    description: Optional[str]
    category: Optional[str]
    total_count: Optional[int]
    price_php: Optional[float]
    status: Optional[str]

class EquipmentOut(BaseModel):
    id: str
    name: str
    description: Optional[str]
    category: Optional[str]
    total_count: int
    available_count: int
    price_php: float
    status: str

# --- Cart ---
class CartItem(BaseModel):
    equipment_id: str
    quantity: int = Field(..., ge=1)

class CartCreate(BaseModel):
    items: List[CartItem]

# --- Rental flow ---
class RentalCreate(BaseModel):
    start_date: datetime
    duration_days: int = Field(..., ge=1)

class RentalReturn(BaseModel):
    rating: int | None = Field(None, ge=1, le=5)
    review: str | None = None
