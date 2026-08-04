import httpx
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

router = APIRouter(prefix="/image-proxy", tags=["images"])

@router.get("")
async def image_proxy(url: str = Query(..., description="Encoded external image URL")):
    """Proxies product images through the backend to avoid CORS errors in browser frontends."""
    if not url.startswith("http://") and not url.startswith("https://"):
        raise HTTPException(status_code=400, detail="Invalid target URL")
        
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
        "Referer": "https://www.google.com/"
    }
    
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            response = await client.get(url, headers=headers)
            
            if response.status_code == 200:
                content_type = response.headers.get("Content-Type", "image/jpeg")
                return Response(content=response.content, media_type=content_type)
            else:
                # Return placeholder SVG if external server blocked us
                return Response(content=get_fallback_svg(), media_type="image/svg+xml")
    except Exception:
        return Response(content=get_fallback_svg(), media_type="image/svg+xml")

def get_fallback_svg() -> bytes:
    """Returns fallback placeholder SVG as bytes."""
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300" viewBox="0 0 24 24" fill="none" stroke="#666" stroke-width="1" stroke-linecap="round" stroke-linejoin="round" style="background:#111;">
      <rect x="3" y="3" width="18" height="18" rx="2" ry="2"/>
      <circle cx="8.5" cy="8.5" r="1.5"/>
      <polyline points="21 15 16 10 5 21"/>
      <text x="50%" y="85%" dominant-baseline="middle" text-anchor="middle" fill="#d4ff00" font-family="monospace" font-size="1.5">IMAGE BLOCKED</text>
    </svg>"""
    return svg.encode("utf-8")
