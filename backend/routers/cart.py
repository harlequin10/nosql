# routers/cart.py
from fastapi import APIRouter, Depends, HTTPException
from auth import get_current_user
from db import db
from models import CartCreate, CartItem
from utils import to_oid
from datetime import datetime

router = APIRouter(prefix="/cart", tags=["cart"])

@router.get("/")
async def get_cart(current=Depends(get_current_user)):
    if current["role"] != "student":
        raise HTTPException(status_code=403, detail="Only students have carts")
    cart = await db.carts.find_one({"student_id": to_oid(current["id"])})
    if not cart:
        return {"student_id": current["id"], "items": []}
    # convert item equipment_id to str
    items = [{"equipment_id": str(item["equipment_id"]), "quantity": item["quantity"]} for item in cart.get("items",[])]
    return {"student_id": current["id"], "items": items}

@router.post("/add")
async def add_to_cart(payload: CartItem, current=Depends(get_current_user)):
    if current["role"] != "student":
        raise HTTPException(status_code=403, detail="Only students can add to cart")
    eq = await db.equipment.find_one({"_id": to_oid(payload.equipment_id)})
    if not eq:
        raise HTTPException(status_code=404, detail="Equipment not found")
    if payload.quantity > eq.get("available_count", 0):
        raise HTTPException(status_code=400, detail="Not enough items available")
    cart = await db.carts.find_one({"student_id": to_oid(current["id"])})
    if not cart:
        new_cart = {"student_id": to_oid(current["id"]), "items": [{"equipment_id": to_oid(payload.equipment_id),"quantity": payload.quantity}], "updated_at": datetime.utcnow()}
        await db.carts.insert_one(new_cart)
        return {"msg":"added"}
    # if exists, update or append
    found=False
    for item in cart["items"]:
        if str(item["equipment_id"]) == payload.equipment_id:
            item["quantity"] += payload.quantity
            found=True
            break
    if not found:
        cart["items"].append({"equipment_id": to_oid(payload.equipment_id), "quantity": payload.quantity})
    await db.carts.update_one({"_id": cart["_id"]}, {"$set":{"items": cart["items"], "updated_at": datetime.utcnow()}})
    return {"msg":"added"}

@router.post("/remove")
async def remove_from_cart(payload: CartItem, current=Depends(get_current_user)):
    if current["role"] != "student":
        raise HTTPException(status_code=403, detail="Only students can remove from cart")
    cart = await db.carts.find_one({"student_id": to_oid(current["id"])})
    if not cart:
        raise HTTPException(status_code=400, detail="Cart empty")
    new_items = []
    for item in cart["items"]:
        if str(item["equipment_id"]) == payload.equipment_id:
            if item["quantity"] > payload.quantity:
                item["quantity"] -= payload.quantity
                new_items.append(item)
            # else skip (remove)
        else:
            new_items.append(item)
    await db.carts.update_one({"_id": cart["_id"]}, {"$set": {"items": new_items, "updated_at": datetime.utcnow()}})
    return {"msg":"removed"}

@router.post("/clear")
async def clear_cart(current=Depends(get_current_user)):
    if current["role"] != "student":
        raise HTTPException(status_code=403, detail="Only students can clear cart")
    await db.carts.delete_one({"student_id": to_oid(current["id"])})
    return {"msg":"cleared"}
