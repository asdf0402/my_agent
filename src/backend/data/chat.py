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
        "INSERT INTO messages (chat_id, role, content) VALUES (?, ?, ?)",
        [
            (chat_id, "user", user_message),
            (chat_id, "assistant", ai_message),
        ],
    )
