from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def root():
    return {
        "status": "running",
        "service": "AI Story Teller API"
    }
