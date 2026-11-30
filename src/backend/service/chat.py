from .agent import graph, checkpointer
import data
import uuid

from fastapi import HTTPException

# post("/chats")
def make_chat(db, user_id, user_message):
    chat_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": chat_id}}

    end_state = graph.invoke({"messages": user_message.user_message},
                                config=config)

    title = end_state["title"]
    user_message = user_message.user_message
    ai_message = end_state["answer"]

    data.make_chat(db, user_id, chat_id, title, user_message, ai_message)  

    return {"chat_id": chat_id, "title": title, "answer": ai_message}

# get("/chats")
def get_chat_list(db, user_id):
    return data.get_chat_list(db, user_id)

# get("/chat/{chat_id}")
def get_chat_message(db, user_id, chat_id):
    messages = data.get_chat_message(db, user_id, chat_id)
    if not messages:
        raise HTTPException(status_code=404, detail="Chat not found")
    return {"chat_id": chat_id, "messages": messages}

# post("/chat/{chat_id}/message")
def agent_answer(db, user_id, chat_id, user_message):
    # LLM을 부르기 전에 본인 대화인지 먼저 확인
    if not data.chat_exists(db, user_id, chat_id):
        raise HTTPException(status_code=404, detail="Chat not found")

    text = user_message.user_message
    config = {"configurable": {"thread_id": chat_id}}
    end_state = graph.invoke({"messages": text}, config=config)
    ai_message = end_state["answer"]

    data.update_messages(db, user_id, chat_id, text, ai_message)
    return {"chat_id": chat_id, "answer": ai_message}

def delete_chat(db, user_id, chat_id):
    if not data.delete_chat(db, user_id, chat_id):
        raise HTTPException(status_code=404, detail="Chat not found")
    # DB의 CASCADE는 LangGraph 대화 상태까지 지우지 않으므로 따로 삭제
    checkpointer.delete_thread(chat_id)