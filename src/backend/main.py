from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from data.postgresql.db_conn import pool
from data.postgresql.db_init import init_db
from web import router as web_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()     # 서버 시작: 테이블이 없으면 생성
    pool.open()   # 연결 풀 열기
    yield
    pool.close()  # 서버 종료: 풀 닫기


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(web_router)