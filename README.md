# my_agent

로컬에서 돌아가는 나만의 AI 에이전트를 구축하는 프로젝트입니다.
KT 에이블스쿨에서 배운 **Agent**와 **Frontend** 내용을 바탕으로 개인적으로 고도화하고 있습니다.

## 기술 스택

- **Backend**: FastAPI, LangGraph, LangChain (OpenAI, Tavily), SQLite
- **Frontend**: React, Vite

## 구조

```
docs/                 API 명세, DB 스키마
src/backend/
  main.py             FastAPI 앱 (시작 시 DB 초기화)
  web/                API 라우터
  service/            비즈니스 로직, LangGraph 에이전트
  data/               DB 접근 (SQLite)
src/front-react/      React 프론트엔드
```

## 에이전트

질문 난이도에 따라 경로를 나누는 LangGraph 그래프입니다.

- `simple` → 단일 에이전트가 바로 답변
- `complex` → 계획(planning) 노드로 처리 (구현 중)

## 실행

`.env`에 `OPENAI_API_KEY`, `TAVILY_API_KEY`를 설정합니다.

```bash
uv sync
cd src/backend && uv run fastapi dev main.py
```

```bash
cd src/front-react && npm install && npm run dev
```

## 문서

- [API 명세](docs/api_specification.md)
- [DB 스키마](docs/db_schema.md)
