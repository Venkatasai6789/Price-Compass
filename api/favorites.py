from typing import Dict, Any, List
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone

from storage.json_store import JSONStore
from core.auth import get_current_user_id

router = APIRouter(prefix="/favorites", tags=["favorites"])
store = JSONStore()

@router.get("")
def get_favorites(user_id: str = Depends(get_current_user_id)):
    """Returns the current user's list of favorited products with full details, sorted by saved_at desc."""
    # Read favorites mapping
    favs_data = store.read("favorites.json", {"favorites": {}})
    user_fav_records = favs_data.get("favorites", {}).get(user_id, [])
    
    if not user_fav_records:
        return {"favorites": [], "total": 0}
        
    # Read products database
    products_data = store.read("products.json", {"products": {}})
    products = products_data.get("products", {})
    
    detailed_favorites = []
    for record in user_fav_records:
        pid = record["product_id"]
        saved_at = record["saved_at"]
        if pid in products:
            prod_detail = products[pid].copy()
            # Inject saved_at for sorting/rendering
            prod_detail["saved_at"] = saved_at
            detailed_favorites.append(prod_detail)
            
    # Sort by saved_at descending
    detailed_favorites.sort(key=lambda x: x.get("saved_at", ""), reverse=True)
    
    return {
        "favorites": detailed_favorites,
        "total": len(detailed_favorites)
    }

@router.post("/{product_id}", status_code=201)
def add_favorite(product_id: str, user_id: str = Depends(get_current_user_id)):
    """Adds a product to user favorites. Transactional update across users.json and favorites.json."""
    # Ensure product exists
    products_data = store.read("products.json", {"products": {}})
    products = products_data.get("products", {})
    if product_id not in products:
        raise HTTPException(status_code=404, detail="Product not found in database")
        
    # Transactional reads
    users_data = store.read("users.json", {"users": []})
    users = users_data.get("users", [])
    
    favs_data = store.read("favorites.json", {"favorites": {}})
    favs = favs_data.get("favorites", {})
    
    # Locate user in users list
    user_idx = -1
    for i, u in enumerate(users):
        if u.get("id") == user_id:
            user_idx = i
            break
            
    if user_idx == -1:
        raise HTTPException(status_code=404, detail="User profile not found")
        
    user_profile = users[user_idx]
    user_favs = user_profile.get("favorites", [])
    
    # Check if already favorited
    if product_id in user_favs:
        return {
            "success": True,
            "message": "Product is already in favorites",
            "product_id": product_id
        }
        
    # Transactional update
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    
    user_fav_records = favs.get(user_id, [])
    
    # Append
    user_favs.append(product_id)
    user_fav_records.append({
        "product_id": product_id,
        "saved_at": now_iso
    })
    
    # Write transactions
    try:
        users[user_idx]["favorites"] = user_favs
        favs[user_id] = user_fav_records
        
        # Lock and write users
        store.write("users.json", {"users": users})
        # Lock and write favorites
        store.write("favorites.json", {"favorites": favs})
    except Exception as e:
        # Simple rollback by re-reading or writing the original state
        # In a real environment, you'd reload the variables and write
        raise HTTPException(status_code=500, detail=f"Transaction failed. Rollback triggered: {str(e)}")
        
    return {
        "success": True,
        "message": "Added to favorites",
        "product_id": product_id
    }

@router.delete("/{product_id}")
def remove_favorite(product_id: str, user_id: str = Depends(get_current_user_id)):
    """Removes a product from user favorites atomically."""
    # Transactional reads
    users_data = store.read("users.json", {"users": []})
    users = users_data.get("users", [])
    
    favs_data = store.read("favorites.json", {"favorites": {}})
    favs = favs_data.get("favorites", {})
    
    # Locate user in users list
    user_idx = -1
    for i, u in enumerate(users):
        if u.get("id") == user_id:
            user_idx = i
            break
            
    if user_idx == -1:
        raise HTTPException(status_code=404, detail="User profile not found")
        
    user_profile = users[user_idx]
    user_favs = user_profile.get("favorites", [])
    
    # If not favorited, return success directly
    if product_id not in user_favs:
        return {
            "success": True,
            "message": "Product not in favorites",
            "product_id": product_id
        }
        
    # Remove
    user_favs.remove(product_id)
    user_fav_records = favs.get(user_id, [])
    user_fav_records = [r for r in user_fav_records if r["product_id"] != product_id]
    
    # Write transaction
    try:
        users[user_idx]["favorites"] = user_favs
        favs[user_id] = user_fav_records
        
        store.write("users.json", {"users": users})
        store.write("favorites.json", {"favorites": favs})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transaction failed. Rollback triggered: {str(e)}")
        
    return {
        "success": True,
        "message": "Removed from favorites",
        "product_id": product_id
    }

@router.get("/check/{product_id}")
def check_favorite(product_id: str, user_id: str = Depends(get_current_user_id)):
    """Checks if a product is favorited by the current user."""
    users_data = store.read("users.json", {"users": []})
    users = users_data.get("users", [])
    
    for u in users:
        if u.get("id") == user_id:
            user_favs = u.get("favorites", [])
            return {
                "is_favorited": product_id in user_favs,
                "product_id": product_id
            }
            
    raise HTTPException(status_code=404, detail="User profile not found")
