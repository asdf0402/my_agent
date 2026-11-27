from fastapi import HTTPException

from .agent import graph, checkpointer
import data
import sqlite3

import uuid

# get("/projects")
def get_project_list(db: sqlite3.Connection, user_id):
    return data.get_project_list(db, user_id)

# post("/project")
def make_project(db, user_id, project_form):
    project_id = data.make_project(
        db,
        user_id,
        project_form.project_name,
        project_form.project_description,
        project_form.project_guideline,
    )
    return {
        "project_id": project_id,
        "project_name": project_form.project_name,
        "project_description": project_form.project_description,
        "project_guideline": project_form.project_guideline,
    }

# get("/project/{project_id}")
def get_project_chats_messages(project_id, user_id, db):
    # 대화가 없는 프로젝트(빈 배열)와 없는 프로젝트(404)를 구분
    if data.get_project(db, user_id, project_id) is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return data.get_project_chats_messages(project_id, user_id, db)

# post("/project/{project_id}/chat")
def make_project_chats(db, user_id, project_id, user_message):
    # 내 프로젝트인지 확인하면서 가이드라인을 가져옴 (LLM 호출 전)
    project = data.get_project(db, user_id, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    chat_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": chat_id}}
    text = user_message.user_message

    end_state = graph.invoke(
        {"messages": text, "project_form": project},  # MyState.project_form (dict)
        config=config,
    )
    title = end_state.get("title") or text[:30]  # 제목 노드가 생기기 전까지 임시
    ai_message = end_state["answer"]

    # data.make_chat이 project_id를 받으므로 그대로 재사용
    data.make_chat(db, user_id, chat_id, title, text, ai_message, project_id=project_id)
    return {"chat_id": chat_id, "project_id": project_id, "title": title, "answer": ai_message}

# post("/project/{project_id}/{chat_id}/message")
def project_agent_answer(project_id, chat_id, user_message, user_id, db):
    # LLM 호출 전에 내 프로젝트의 대화인지 확인 + 가이드라인을 위해 프로젝트 조회
    project = data.get_project(db, user_id, project_id)
    if project is None or not data.chat_in_project(db, user_id, project_id, chat_id):
        raise HTTPException(status_code=404, detail="Chat not found")

    text = user_message.user_message
    config = {"configurable": {"thread_id": chat_id}}
    end_state = graph.invoke({"messages": text, "project_form": project}, config=config)
    ai_message = end_state["answer"]

    # 질문·답변 저장 + chats.updated_at 갱신 (일반 대화와 같은 함수 재사용)
    data.update_messages(db, user_id, chat_id, text, ai_message)
    return {"chat_id": chat_id, "answer": ai_message}

# delete("/project/{project_id}")
def delete_project(db, user_id, project_id):
    chat_ids = data.delete_project(db, user_id, project_id)
    if chat_ids is None:
        raise HTTPException(status_code=404, detail="Project not found")
    # DB의 CASCADE는 LangGraph 대화 상태까지 지우지 않으므로 대화마다 따로 삭제
    for chat_id in chat_ids:
        checkpointer.delete_thread(chat_id)
