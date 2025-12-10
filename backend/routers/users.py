# routers/users.py
from fastapi import APIRouter, Depends, HTTPException, status
from db import db
from models import UserCreate, UserOut
from auth import hash_password, verify_password, create_access_token, get_current_user
from utils import oid_str, to_oid
from datetime import datetime

router = APIRouter(prefix="/users", tags=["users"])

# helper
def user_out_from_db(doc):
    return UserOut(
        id=str(doc["_id"]),
        email=doc["email"],
        full_name=doc.get("full_name",""),
        role=doc["role"],
        is_active=doc.get("is_active", True),
        created_at=doc.get("created_at")
    )

@router.post("/register", response_model=UserOut)
async def register(user: UserCreate):
    # Students register only; managers add staff through manager endpoints.
    if user.role != "student":
        raise HTTPException(status_code=403, detail="Only students may self-register")
    exists = await db.users.find_one({"email": user.email})
    if exists:
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed = hash_password(user.password)
    doc = {
        "email": user.email,
        "full_name": user.full_name,
        "hashed_password": hashed,
        "role": "student",
        "is_active": True,
        "created_at": datetime.utcnow(),
        "created_by": None
    }
    res = await db.users.insert_one(doc)
    doc["_id"] = res.inserted_id
    return user_out_from_db(doc)

from fastapi.security import OAuth2PasswordRequestForm

@router.post("/token")
async def login_token(form: OAuth2PasswordRequestForm = Depends()):
    # form.username = email, form.password = password
    user = await db.users.find_one({"email": form.username})
    if not user:
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    if not verify_password(form.password, user["hashed_password"]):
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    token = create_access_token({"id": str(user["_id"]), "email": user["email"], "role": user["role"]})
    return {"access_token": token, "token_type": "bearer"}

# Manager-only: create staff or manager user
@router.post("/create_user", response_model=UserOut)
async def create_user(user: UserCreate, current=Depends(get_current_user)):
    if current["role"] != "manager":
        raise HTTPException(status_code=403, detail="Only manager can create users")
    # allow creating staff or manager
    if user.role not in ["staff", "manager", "student"]:
        raise HTTPException(status_code=400, detail="Invalid role")
    # students created by manager must still have student email domain if role student
    exists = await db.users.find_one({"email": user.email})
    if exists:
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed = hash_password(user.password)
    doc = {
        "email": user.email,
        "full_name": user.full_name,
        "hashed_password": hashed,
        "role": user.role,
        "is_active": True,
        "created_at": datetime.utcnow(),
        "created_by": to_oid(current["id"])
    }
    res = await db.users.insert_one(doc)
    doc["_id"] = res.inserted_id
    return user_out_from_db(doc)

# Basic endpoint to list users (manager only)
@router.get("/", response_model=list[UserOut])
async def list_users(current=Depends(get_current_user)):
    if current["role"] != "manager":
        raise HTTPException(status_code=403, detail="Only manager can list users")
    cursor = db.users.find({})
    out = []
    async for doc in cursor:
        out.append(user_out_from_db(doc))
    return out
