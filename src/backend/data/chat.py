import sqlite3


def make_chat(
    db: sqlite3.Connection,
    user_id: str,
    chat_id: str,
    title: str,
    user_message: str,
    ai_message: str,
    project_id: str | None = None,
) -> None:
    """새 대화(chats 1행)와 첫 질문·답변(messages 2행)을 저장한다.

    commit은 하지 않는다. 요청이 끝날 때 get_db가 한 번에 commit/rollback한다.
    """
    db.execute(
        "INSERT INTO chats (id, user_id, project_id, title) VALUES (?, ?, ?, ?)",
        (chat_id, user_id, project_id, title),
    )
    db.executemany(
        "INSERT INTO messages (chat_id, user_id, role, content) VALUES (?, ?, ?, ?)",
        [
            (chat_id, user_id, "user", user_message),
            (chat_id, user_id, "assistant", ai_message),
        ],
    )


def get_chat_list(db: sqlite3.Connection, user_id: str) -> list[dict]:
    """일반 대화(project_id가 NULL) 목록을 최근 대화 순으로 돌려준다."""
    rows = db.execute(
        """
        SELECT id AS chat_id, title, updated_at
        FROM chats
        WHERE user_id = ? AND project_id IS NULL
        ORDER BY updated_at DESC
        """,
        (user_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def get_chat_message(db: sqlite3.Connection, user_id: str, chat_id: str) -> list[dict]:
    """대화의 메시지를 오래된 순으로 돌려준다. 본인 대화가 아니면 빈 리스트."""
    rows = db.execute(
        """
        SELECT id, role, content, created_at
        FROM messages
        WHERE chat_id = ? AND user_id = ?
        ORDER BY id
        """,
        (chat_id, user_id),
    ).fetchall()
    return [dict(row) for row in rows]

# post("/chat/{chat_id}/message")
def chat_exists(db: sqlite3.Connection, user_id: str, chat_id: str) -> bool:
    """본인 대화가 있으면 True."""
    row = db.execute(
        "SELECT 1 FROM chats WHERE id = ? AND user_id = ?",
        (chat_id, user_id),
    ).fetchone()
    return row is not None

# post("/chat/{chat_id}/message")
def update_messages(
    db: sqlite3.Connection,
    user_id: str,
    chat_id: str,
    user_message: str,
    ai_message: str,
) -> None:
    """기존 대화에 질문·답변(messages 2행)을 추가하고, 대화 목록 정렬용 updated_at을 갱신한다."""
    db.executemany(
        "INSERT INTO messages (chat_id, user_id, role, content) VALUES (?, ?, ?, ?)",
        [
            (chat_id, user_id, "user", user_message),
            (chat_id, user_id, "assistant", ai_message),
        ],
    )
    db.execute(
        "UPDATE chats SET updated_at = CURRENT_TIMESTAMP WHERE id = ? AND user_id = ?",
        (chat_id, user_id),
    )


def delete_chat(db: sqlite3.Connection, user_id: str, chat_id: str) -> bool:
    """본인 대화를 삭제한다. messages는 ON DELETE CASCADE로 같이 지워진다.

    지운 행이 있으면 True, 없는 대화이거나 남의 대화면 False.
    """
    cur = db.execute(
        "DELETE FROM chats WHERE id = ? AND user_id = ?",
        (chat_id, user_id),
    )
    return cur.rowcount > 0
