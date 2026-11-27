from fastapi import APIRouter
from .chat import router as agent_router
from .project import router as project_router

router = APIRouter()

router.include_router(agent_router)
router.include_router(project_router)