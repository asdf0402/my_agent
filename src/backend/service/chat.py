from .agent import graph 
import data
import uuid

def make_chat(user_id, user_message):
    chat_id = str(uuid.uuid4())
    data.make_chat(user_id, chat_id)
    config = chat_id
    