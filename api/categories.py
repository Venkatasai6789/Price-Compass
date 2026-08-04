from fastapi import APIRouter

router = APIRouter(prefix="/categories", tags=["categories"])

@router.get("")
def get_categories():
    return {
        "categories": [
            {"id": "all", "label": "All", "icon": "grid"},
            {"id": "mobiles", "label": "Mobiles", "icon": "smartphone"},
            {"id": "fashion", "label": "Fashion", "icon": "shirt"},
            {"id": "shoes", "label": "Shoes", "icon": "footprints"},
            {"id": "electronics", "label": "Electronics", "icon": "cpu"},
            {"id": "home", "label": "Home", "icon": "home"}
        ]
    }
