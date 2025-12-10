# routers/equipment.py
from fastapi import APIRouter, Depends, HTTPException
from db import db
from models import EquipmentCreate, EquipmentOut, EquipmentUpdate
from auth import get_current_user
from utils import oid_str, to_oid
from datetime import datetime
from models import EquipmentCreate

router = APIRouter(prefix="/equipment", tags=["equipment"])

def doc_to_equipment_out(doc):
    return EquipmentOut(
        id=str(doc["_id"]),
        name=doc["name"],
        description=doc.get("description",""),
        category=doc.get("category",""),
        total_count=doc.get("total_count",0),
        available_count=doc.get("available_count",0),
        price_php=(doc.get("price_cents",0)/100.0),
        status=doc.get("status","")
    )

# Manager: create equipment
@router.post("/", response_model=EquipmentOut)
async def create_equipment(e: EquipmentCreate, current=Depends(get_current_user)):
    if current["role"] != "manager":
        raise HTTPException(status_code=403, detail="Only manager can create equipment")
    price_cents = int(round(e.price_php * 100))
    doc = {
        "name": e.name,
        "description": e.description,
        "category": e.category,
        "total_count": e.total_count,
        "available_count": e.total_count,
        "price_cents": price_cents,
        "status": e.status,
        "created_at": datetime.utcnow()
    }
    res = await db.equipment.insert_one(doc)
    doc["_id"] = res.inserted_id
    return doc_to_equipment_out(doc)

# List equipment (all roles)
@router.get("/", response_model=list[EquipmentOut])
async def list_equipment():
    cursor = db.equipment.find({})
    out = []
    async for doc in cursor:
        out.append(doc_to_equipment_out(doc))
    return out

# Manager: update equipment details (price, name, total_count)
@router.put("/{equipment_id}", response_model=EquipmentOut)
async def update_equipment(equipment_id: str, update: EquipmentUpdate, current=Depends(get_current_user)):
    if current["role"] != "manager":
        raise HTTPException(status_code=403, detail="Only manager can update equipment")
    doc = await db.equipment.find_one({"_id": to_oid(equipment_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Equipment not found")
    update_data = {}
    if update.name is not None: update_data["name"] = update.name
    if update.description is not None: update_data["description"] = update.description
    if update.category is not None: update_data["category"] = update.category
    if update.total_count is not None:
        # adjust available_count relative to total_count change
        diff = update.total_count - doc.get("total_count",0)
        update_data["total_count"] = update.total_count
        update_data["available_count"] = doc.get("available_count",0) + diff
        if update_data["available_count"] < 0:
            update_data["available_count"] = 0
    if update.price_php is not None:
        update_data["price_cents"] = int(round(update.price_php * 100))
    if update.status is not None:
        update_data["status"] = update.status
    await db.equipment.update_one({"_id": to_oid(equipment_id)}, {"$set": update_data})
    doc = await db.equipment.find_one({"_id": to_oid(equipment_id)})
    return doc_to_equipment_out(doc)

# Staff: update available_count & status (staff cannot create accounts so manager manages accounts)
@router.patch("/{equipment_id}/inventory", response_model=EquipmentOut)
async def staff_update_inventory(equipment_id: str, payload: dict, current=Depends(get_current_user)):
    if current["role"] not in ["manager", "staff"]:
        raise HTTPException(status_code=403, detail="Only staff or manager can update inventory")
    doc = await db.equipment.find_one({"_id": to_oid(equipment_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Equipment not found")
    update = {}
    if "available_count" in payload:
        update["available_count"] = int(payload["available_count"])
    if "status" in payload:
        update["status"] = payload["status"]
    if update:
        await db.equipment.update_one({"_id": to_oid(equipment_id)}, {"$set": update})
    doc = await db.equipment.find_one({"_id": to_oid(equipment_id)})
    return doc_to_equipment_out(doc)
