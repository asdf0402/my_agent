import os
import sqlite3
from collections.abc import Iterator
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]  # data/sqlite/db.py → src/backend
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"

# 환경변수 DB_PATH가 있으면 그 경로를, 없으면 src/backend/app.db를 사용
DB_PATH = Path(os.getenv("DB_PATH", BACKEND_DIR / "app.db"))


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # row["title"]처럼 컬럼명으로 접근
    conn.execute("PRAGMA foreign_keys = ON")  # 연결마다 켜야 CASCADE가 동작
    return conn


def init_db() -> None:
    """서버 시작 시 한 번 실행: 테이블 생성 + WAL 모드 설정."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = connect()
    try:
        # WAL: 읽기와 쓰기가 서로를 덜 막음. DB 파일에 저장되는 설정이라 한 번만 하면 됨
        conn.execute("PRAGMA journal_mode = WAL")
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI 의존성: 요청마다 연결을 열고, 끝나면 commit/rollback 후 닫음."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
