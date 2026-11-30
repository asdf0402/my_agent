# my_agent

my_agent는 이 에이전트를 실제 AI 서비스 수준으로 다시 구현하는 개인 프로젝트입니다.
KT 에이블스쿨에서 배우지 못한 부분을 보완하여 로컬에서 돌아가는 나만의 에이전트를 만드는 것이 목표입니다. 
대화와 프로젝트를 DB에 저장·조회하는 것부터 시작해, 사용자를 기억하는 장기 메모리와 복잡한 질문을 여러 에이전트가 나눠 처리하는 병렬 실행까지 직접 구현합니다.

## 화면

![첫 화면](images/main.png)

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

## 에이전트 구조 (설계)

![에이전트 구조](images/agent_architecture.svg)

Router가 질문 난이도를 나눕니다. simple과 common은 바로 답하고, complex는 계획을 세운 뒤 Advisor가 서브에이전트 3개를 병렬로 실행합니다. Advisor가 결과를 모아 최종 답변을 만듭니다. 아직 구현 전인 목표 구조입니다.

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
