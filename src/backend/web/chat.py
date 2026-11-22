import sqlite3

from fastapi import APIRouter, Depends
import service as srv
from data.sqlite.db import get_db

from .model import user_message

router = APIRouter()

user_id = "me"

@router.post("/chats")
def make_chat(user_message: user_message, db: sqlite3.Connection = Depends(get_db)):
    return srv.make_chat(db, user_id, user_message)

@router.get("/chats")
def get_chat_list(db: sqlite3.Connection = Depends(get_db)):
    return srv.get_chat_list(db, user_id)

@router.get("/chat/{chat_id}")
def get_chat_message(chat_id, db: sqlite3.Connection = Depends(get_db)):
    return srv.get_chat_message(db=db, user_id=user_id, chat_id=chat_id)

@router.post("/chat/{chat_id}/message")
def agent_answer(chat_id, user_message: user_message, db: sqlite3.Connection = Depends(get_db)):
    return srv.agent_answer(db, user_id, chat_id, user_message)

@router.delete("/chat/{chat_id}", status_code=204)
def delete_chat(chat_id, db: sqlite3.Connection = Depends(get_db)):
    srv.delete_chat(db=db, user_id=user_id, chat_id=chat_id)