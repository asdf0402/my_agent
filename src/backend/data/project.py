import sqlite3
import uuid

# get("/projects")
def get_project_list(db: sqlite3.Connection, user_id: str):
    rows = db.execute(
        """
        SELECT p.id AS project_id,
               p.name AS project_name,
               p.description AS project_description,
               p.updated_at,
               c.id AS chat_id,
               c.title AS chat_title,
               c.updated_at AS chat_updated_at
        FROM projects p
        LEFT JOIN chats c ON c.project_id = p.id AND c.user_id = p.user_id
        WHERE p.user_id = ?
        ORDER BY p.updated_at DESC, c.updated_at DESC
        """,
        (user_id,),
    ).fetchall()

    return rows

# post("/project")
def make_project(
    db: sqlite3.Connection,
    user_id: str,
    name: str,
    description: str,
    guideline: str,
) -> str:
    project_id = str(uuid.uuid4())
    db.execute(
        """
        INSERT INTO projects (id, user_id, name, description, guideline)
        VALUES (?, ?, ?, ?, ?)
        """,
        (project_id, user_id, name, description, guideline),
    )
    return project_id

# get("/project/{project_id}")
def get_project_chats_messages(project_id, user_id, db):
    rows = db.execute(
        """
        SELECT chat_id, id, role, content, created_at
        FROM messages
        WHERE chat_id IN (SELECT id FROM chats WHERE project_id = ? AND user_id = ?)
        ORDER BY chat_id, id
        """, 
        (project_id, user_id)
    ).fetchall()
    return [dict(row) for row in rows]

# post("/project/{project_id}/chat") & post("/project/{project_id}/{chat_id}/message")
def get_project(db, user_id, project_id) -> dict | None:
    row = db.execute(
        """
        SELECT id AS project_id,
               name AS project_name,
               description AS project_description,
               guideline AS project_guideline
        FROM projects
        WHERE id = ? AND user_id = ?
        """,
        (project_id, user_id),
    ).fetchone()
    return dict(row) if row else None

# post("/project/{project_id}/{chat_id}/message")
def chat_in_project(db, user_id, project_id, chat_id) -> bool:
    """내 대화이면서 이 프로젝트에 속하면 True."""
    row = db.execute(
        "SELECT 1 FROM chats WHERE id = ? AND user_id = ? AND project_id = ?",
        (chat_id, user_id, project_id),
    ).fetchone()
    return row is not None

# delete("/project/{project_id}")
def delete_project(db, user_id, project_id) -> list[str] | None:
    """프로젝트를 삭제한다. 안의 chats와 messages는 ON DELETE CASCADE로 같이 지워진다.

    지워진 대화 id 목록을 돌려준다 (LangGraph 대화 상태 정리용).
    없는 프로젝트이거나 남의 프로젝트면 None.
    """
    # CASCADE로 지워지기 전에 대화 id를 먼저 모아둠
    chat_ids = [
        row["id"]
        for row in db.execute(
            "SELECT id FROM chats WHERE project_id = ? AND user_id = ?",
            (project_id, user_id),
        ).fetchall()
    ]
    cur = db.execute(
        "DELETE FROM projects WHERE id = ? AND user_id = ?",
        (project_id, user_id),
    )
    if cur.rowcount == 0:
        return None
    return chat_ids
