from fastapi import APIRouter
from .chat import router as agent_router

router = APIRouter()

router.include_router(agent_router)