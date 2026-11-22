from contextlib import asynccontextmanager

from fastapi import FastAPI

from data.sqlite.db import init_db
from web import router as web_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # 서버 시작: 테이블이 없으면 생성
    yield
    # 서버 종료: 연결은 요청마다 닫히므로 따로 정리할 것 없음


app = FastAPI(lifespan=lifespan)

app.include_router(web_router)
