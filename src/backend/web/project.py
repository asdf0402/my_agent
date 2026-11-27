from fastapi import APIRouter, Depends

from data.sqlite.db import get_db
import sqlite3

import service as srv
from .model import project_form
from .model import user_message

router = APIRouter()

user_id = "me"

@router.get("/projects")
def get_project_list(db: sqlite3.Connection = Depends(get_db)):
    return srv.get_project_list(db, user_id)

@router.post("/project", status_code=201)
def make_project(project_form: project_form, db: sqlite3.Connection = Depends(get_db)):
    return srv.make_project(db, user_id, project_form)

@router.get("/project/{project_id}")
def get_project_chats(project_id, db: sqlite3.Connection = Depends(get_db)):
    return srv.get_project_chats_messages(project_id, user_id, db)

@router.post("/project/{project_id}/chat", status_code=201)
def make_project_chats(project_id, user_message: user_message, db: sqlite3.Connection = Depends(get_db)):
    return srv.make_project_chats(db, user_id, project_id, user_message)

@router.post("/project/{project_id}/{chat_id}/message")
def project_agent_answer(project_id, chat_id, user_message: user_message, db: sqlite3.Connection = Depends(get_db)):
    return srv.project_agent_answer(
        project_id=project_id, chat_id=chat_id,
        user_message=user_message, user_id=user_id, db=db,
    )

@router.delete("/project/{project_id}", status_code=204)
def delete_project(project_id, db: sqlite3.Connection = Depends(get_db)):
    srv.delete_project(db, user_id, project_id)