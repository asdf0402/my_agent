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

def get_project_information(db, user_id, project_id) -> dict:
    """프로젝트 정보를 테이블당 키 하나로 묶어 dict로 반환한다.
    권한 검사는 하지 않는다."""
    row = db.execute(
        """
        -- projects: 프로젝트 기본 정보 + 회사 이름
        SELECT json_build_object(
                   'name', p.name, 'organization_id', p.organization_id,
                   'description', p.description, 'guideline', p.guideline,
                   'status', p.status, 'health', p.health,
                   'start_date', p.start_date, 'due_date', p.due_date,
                   'is_company_wide', p.is_company_wide,
                   'organization_name', o.name
               ) AS project_information,
               -- project_members: 내 역할 + 멤버 목록
               json_build_object(
                   'my_role', me.role,
                   'members', COALESCE((
                       SELECT json_agg(json_build_object(
                                  'username', u.username, 'role', pm.role,
                                  'team', u.team, 'position', u.position)
                              ORDER BY pm.role, u.username)
                       FROM project_members pm
                       JOIN users u ON u.id = pm.user_id
                       WHERE pm.project_id = p.id
                   ), '[]')
               ) AS project_members,
               -- tasks: 완료된 업무 개수 + 완료되지 않은 업무 목록
               json_build_object(
                   'done_count', (SELECT count(*) FROM tasks t
                                  WHERE t.project_id = p.id AND t.status = 'done'),
                   'open_tasks', COALESCE((
                       SELECT json_agg(json_build_object(
                                  'title', t.title, 'status', t.status, 'priority', t.priority,
                                  'assignee', u.username, 'due_date', t.due_date, 'criteria', t.criteria)
                              ORDER BY t.due_date NULLS LAST, t.created_at)
                       FROM tasks t
                       LEFT JOIN users u ON u.id = t.assignee_id
                       WHERE t.project_id = p.id AND t.status <> 'done'
                   ), '[]')
               ) AS project_tasks,
               -- board_posts: 해결되지 않은 이슈·위험 + 고정글
               COALESCE((
                   SELECT json_agg(json_build_object(
                              'category', b.category, 'title', b.title, 'status', b.status,
                              'priority', b.priority, 'owner', u.username, 'due_date', b.due_date)
                          ORDER BY b.is_pinned DESC, b.created_at DESC)
                   FROM board_posts b
                   LEFT JOIN users u ON u.id = b.owner_id
                   WHERE b.project_id = p.id
                     AND ((b.category IN ('issue', 'risk') AND b.status <> 'resolved') OR b.is_pinned)
               ), '[]') AS project_posts,
               -- documents: RAG 색인이 끝난 문서 목록
               COALESCE((
                   SELECT json_agg(json_build_object('title', d.title, 'file_type', d.file_type)
                          ORDER BY d.created_at DESC)
                   FROM documents d
                   WHERE d.project_id = p.id AND d.status = 'indexed'
               ), '[]') AS project_documents
        FROM projects p
        LEFT JOIN project_members me ON me.project_id = p.id AND me.user_id = %s
        LEFT JOIN organizations o ON o.id = p.organization_id
        WHERE p.id = %s
        """,
        (user_id, project_id),
    ).fetchone()
    return row


#service/auth
def get_project_organization(db, project_id) -> dict | None:
    """프로젝트가 없으면 None, 있으면 {"organization_id": ...}"""
    return db.execute(
        "SELECT organization_id FROM projects WHERE id = %s", (project_id,)
    ).fetchone()

#service/auth
def get_user_organization(db, user_id) -> dict | None:
    """유저가 없으면 None, 있으면 {"organization_id": ...}"""
    return db.execute(
        "SELECT organization_id FROM users WHERE id = %s", (user_id,)
    ).fetchone()

#service/auth
def is_project_member(db, project_id, user_id) -> bool:
    row = db.execute(
        "SELECT 1 FROM project_members WHERE project_id = %s AND user_id = %s",
        (project_id, user_id),
    ).fetchone()
    return row is not None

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
