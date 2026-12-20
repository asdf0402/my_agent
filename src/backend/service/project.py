from fastapi import HTTPException

from .agent import agent, checkpointer
from .auth import check_project_access
from .context import get_context
import data
import sqlite3

import uuid

# get("/projects")
def get_project_list(db: sqlite3.Connection, user_id):
    rows = data.get_project_list(db, user_id)
    # project_id → 프로젝트 dict (dict는 삽입 순서를 유지하므로 정렬 순서가 보존됨)
    projects = {}
    for row in rows:
        project_id = row["project_id"]
        if project_id not in projects:
            projects[project_id] = {
                "project_id": project_id,
                "project_name": row["project_name"],
                "project_description": row["project_description"],
                "updated_at": row["updated_at"],
                "chats": [],
            }
        if row["chat_id"] is not None:  # 채팅 없는 프로젝트는 LEFT JOIN으로 NULL 한 줄이 옴
            projects[project_id]["chats"].append({
                "chat_id": row["chat_id"],
                "title": row["chat_title"],
                "updated_at": row["chat_updated_at"],
            })

    return list(projects.values())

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
def first_project_chats(db, user_id, project_id, agent_input):
    # LLM 호출 전 권한 검사
    denied = check_project_access(db, user_id, project_id)
    if denied:
        raise HTTPException(status_code=403, detail=denied)

    my_ctx = get_context(db, user_id, project_id)
    chat_id = str(uuid.uuid4())
    text = agent_input.user_message
    mode = agent_input.mode
    config = {"configurable": {"thread_id": chat_id}}
    end_state = agent.invoke(
        {"messages": text , "status": "new", "is_project": True, "mode": mode}, 
        config=config,
        context=my_ctx
    )
    return end_state["answer"]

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
    end_state = agent.invoke({"messages": text, "project_form": project}, config=config)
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