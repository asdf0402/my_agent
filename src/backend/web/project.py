from fastapi import APIRouter
import service as srv

from .model import project_form
from .model import user_message

router = APIRouter()

user_id = "me"

@router.get("/projects")
def get_project_list():
    return srv.get_project_list

@router.post("/project")
def make_project(project_form: project_form):
    return srv.make_project(user_id, project_form)

@router.get("/project/{project_id}")
def get_project_chats(project_id):
    return srv.get_project_chats(user_id, project_id)

@router.post("/project/{project_id}/chat")
def make_project_chats(project_id, user_message: user_message):
    return srv.get_project_chats(user_id, project_id, user_message)

@router.post("/project/{project_id}/{chat_id}/message")
def project_agent_answer(project_id, chat_id, user_message: user_message):
    return srv.project_agent_answer(user_id, project_id, chat_id, user_message)

@router.delete("/project/{project_id}")
def delete_project(project_id):
    return srv.delete_project(user_id, project_id)