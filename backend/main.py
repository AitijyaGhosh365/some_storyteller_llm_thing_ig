from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers.story import router as story_router
from routers.companion import router as companion_router
from routers.health import router as health_router

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(story_router)
app.include_router(companion_router)
app.include_router(health_router)
