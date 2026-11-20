from fastapi import APIRouter
import service as srv

router = APIRouter()

@router.get("/chats")
def get_chat_list():
    return srv.get_chat_list

@router.post("chats")
def make_chat():
    return srv.make_chat

@router.get("/chats/{chat_id}")
def get_chat():
    return srv.get_chat

@router.get
