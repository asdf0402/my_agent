"""PostgreSQL 스키마 초기화.

    python db_init.py           # 테이블이 없을 때만 schema.sql 적용
    python db_init.py --reset   # 모든 테이블을 지우고 다시 만듦 (데이터 전부 삭제)
"""
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

SCHEMA = Path(__file__).with_name("schema.sql")


def init_db(reset: bool = False) -> None:
    load_dotenv()
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL이 없습니다. .env를 확인하세요.")
    with psycopg.connect(url) as conn:
        exists = conn.execute("SELECT to_regclass('public.organizations') IS NOT NULL").fetchone()[0]
        if exists and not reset:
            return
        if reset:
            conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
        conn.execute(SCHEMA.read_text(encoding="utf-8"))
    print("DB 초기화 완료")