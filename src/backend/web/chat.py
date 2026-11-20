from fastapi import APIRouter
import service as srv

from .model import user_message

router = APIRouter()


@router.post("chats") 
def make_chat(user_message: user_message):
    return srv.make_chat(user_message)

@router.get("/chats")
def get_chat_list():
    return srv.get_chat_list

@router.get("/chats/{chat_id}")
def get_chat(chat_id):
    return srv.get_chat(chat_id)

@router.post("/chats/{chat_id}/message")
def agent_answer(chat_id, user_message: user_message):
    return srv.agent_answer(user_message)

@router.delete("/chat/{chat_id}")
def delete_chat(chat_id):
    return srv.delete_chat(chat_id)