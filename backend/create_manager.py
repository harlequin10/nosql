import asyncio
from db import db
from auth import hash_password
from datetime import datetime

async def create_manager():
    email = "admin@msugensan.edu.ph"
    password = "admin123"
    full_name = "Admin User"
    role = "manager"

    # Check if manager already exists
    exists = await db.users.find_one({"email": email})
    if exists:
        print("Manager already exists!")
        return

    hashed = hash_password(password)
    doc = {
        "email": email,
        "full_name": full_name,
        "hashed_password": hashed,
        "role": role,
        "is_active": True,
        "created_at": datetime.utcnow(),
        "created_by": None
    }

    res = await db.users.insert_one(doc)
    print(f"Manager created with ID: {res.inserted_id}")

asyncio.run(create_manager())
