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
def get_chat_list():
    return srv.get_chat_list

@router.get("/chats/{chat_id}")
def get_chat(chat_id):
    return srv.get_chat(user_id, chat_id)

@router.post("/chats/{chat_id}/message")
def agent_answer(chat_id, user_message: user_message):
    return srv.agent_answer(user_id, user_message)

@router.delete("/chat/{chat_id}")
def delete_chat(chat_id):
    return srv.delete_chat(user_id, chat_id)