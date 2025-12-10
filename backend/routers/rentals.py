# routers/rentals.py
from fastapi import APIRouter, Depends, HTTPException
from auth import get_current_user
from db import db
from utils import to_oid, add_days
from models import RentalCreate, RentalReturn
from datetime import datetime

router = APIRouter(prefix="/rentals", tags=["rentals"])

# Create rental from cart (student)
@router.post("/create")
async def create_rental(payload: RentalCreate, current=Depends(get_current_user)):
    if current["role"] != "student":
        raise HTTPException(status_code=403, detail="Only students can create rentals")
    cart = await db.carts.find_one({"student_id": to_oid(current["id"])})
    if not cart or not cart.get("items"):
        raise HTTPException(status_code=400, detail="Cart is empty")
    # check availability and compute price
    items = []
    total_cents = 0
    for it in cart["items"]:
        eq = await db.equipment.find_one({"_id": it["equipment_id"]})
        if not eq:
            raise HTTPException(status_code=404, detail=f"Equipment {it['equipment_id']} not found")
        if it["quantity"] > eq.get("available_count", 0):
            raise HTTPException(status_code=400, detail=f"Not enough {eq['name']} available")
        price_cents = eq.get("price_cents", 0)
        items.append({
            "equipment_id": it["equipment_id"],
            "quantity": it["quantity"],
            "price_cents_at_rental": price_cents
        })
        total_cents += price_cents * it["quantity"] * payload.duration_days
    # reduce equipment available_count
    for it in items:
        await db.equipment.update_one({"_id": it["equipment_id"]}, {"$inc": {"available_count": -it["quantity"]}})
    rental_doc = {
        "student_id": to_oid(current["id"]),
        "items": items,
        "start_date": payload.start_date,
        "duration_days": payload.duration_days,
        "due_date": add_days(payload.start_date, payload.duration_days),
        "returned": False,
        "returned_at": None,
        "total_price_cents": total_cents,
        "status": "ongoing",
        "rating": None,
        "review": None,
        "created_at": datetime.utcnow()
    }
    res = await db.rentals.insert_one(rental_doc)
    # clear cart
    await db.carts.delete_one({"student_id": to_oid(current["id"])})
    return {"rental_id": str(res.inserted_id), "total_php": total_cents/100.0, "due_date": rental_doc["due_date"]}

# Student returns rental (set returned=True) and then may add rating and review
@router.post("/{rental_id}/return")
async def return_rental(rental_id: str, payload: RentalReturn, current=Depends(get_current_user)):
    rental = await db.rentals.find_one({"_id": to_oid(rental_id)})
    if not rental:
        raise HTTPException(status_code=404, detail="Rental not found")
    if str(rental["student_id"]) != current["id"] and current["role"] != "manager":
        raise HTTPException(status_code=403, detail="Not allowed to return this rental")
    if rental.get("returned"):
        raise HTTPException(status_code=400, detail="Already returned")
    # increment available_count back
    for it in rental["items"]:
        await db.equipment.update_one({"_id": it["equipment_id"]}, {"$inc": {"available_count": it["quantity"]}})
    updates = {"returned": True, "returned_at": datetime.utcnow(), "status": "completed"}
    if payload.rating is not None:
        updates["rating"] = payload.rating
    if payload.review is not None:
        updates["review"] = payload.review
    await db.rentals.update_one({"_id": to_oid(rental_id)}, {"$set": updates})
    return {"msg":"returned"}

# List rentals for current user (manager sees all)
@router.get("/")
async def list_rentals(current=Depends(get_current_user)):
    if current["role"] == "manager":
        cursor = db.rentals.find({})
    else:
        cursor = db.rentals.find({"student_id": to_oid(current["id"])})
    out = []
    async for doc in cursor:
        out.append({
            "id": str(doc["_id"]),
            "student_id": str(doc["student_id"]),
            "items": [{"equipment_id": str(i["equipment_id"]), "quantity": i["quantity"], "price_php": i["price_cents_at_rental"]/100.0} for i in doc["items"]],
            "start_date": doc["start_date"],
            "due_date": doc["due_date"],
            "returned": doc["returned"],
            "rating": doc.get("rating"),
            "review": doc.get("review"),
            "total_php": doc.get("total_price_cents",0)/100.0,
            "status": doc.get("status")
        })
    return out
