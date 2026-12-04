from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from data.sqlite.db import init_db
from web import router as web_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # 서버 시작: 테이블이 없으면 생성
    yield
    # 서버 종료: 연결은 요청마다 닫히므로 따로 정리할 것 없음


app = FastAPI(lifespan=lifespan)

# 프론트(Vite 개발 서버)에서 오는 요청 허용
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(web_router)
