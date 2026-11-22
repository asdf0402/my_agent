from .agent import graph 
import data
import uuid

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