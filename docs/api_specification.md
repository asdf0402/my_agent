# API 명세서

## 엔드포인트 요약

### 대화

| 기능       | Method | Endpoint                |
| -------- | ------ | ----------------------- |
| 대화 생성    | POST   | /chats                  |
| 대화 목록 조회 | GET    | /chats                  |
| 특정 대화 조회 | GET    | /chat/{chat_id}         |
| 메시지 전송   | POST   | /chat/{chat_id}/message |
| 대화 삭제    | DELETE | /chat/{chat_id}         |

### 프로젝트

| 기능            | Method | Endpoint                                |
| ------------- | ------ | --------------------------------------- |
| 프로젝트 조회       | GET    | /projects                               |
| 프로젝트 생성       | POST   | /project                                |
| 프로젝트 메시지 조회   | GET    | /project/{project_id}                   |
| 프로젝트에서 대화 생성  | POST   | /project/{project_id}/chat              |
| 프로젝트에서 대화     | POST   | /project/{project_id}/{chat_id}/message |
| 프로젝트 삭제       | DELETE | /project/{project_id}                   |

## 에러 응답

| 상태 코드                       | 상황                             |
| --------------------------- | ------------------------------ |
| `404 Not Found`             | 없는 대화·프로젝트이거나 본인 것이 아님         |
| `422 Unprocessable Entity`  | 요청 본문 형식이 틀림 (필드 누락, 타입 불일치 등) |
| `500 Internal Server Error` | 서버·LLM 호출 오류                   |

```json
{ "detail": "Chat not found" }
```

## 대화

### 대화 생성

`POST /chats`

첫 메시지로 새 대화를 만들고 AI 답변을 받는다. 프로젝트에 속하지 않는 일반 대화가 된다.

**Request**

```json
{
  "user_message": "파이썬 리스트 정렬 어떻게 해?"
}
```

**Response** `201 Created`

```json
{
  "chat_id": "3f2b8c1e-7a4d-4e9b-9c2a-1d5e6f7a8b9c",
  "title": "파이썬 리스트 정렬 어떻게 해?",
  "answer": "sorted() 함수를 쓰면 돼요."
}
```

### 대화 목록 조회

`GET /chats`

일반 대화(프로젝트에 속하지 않은 대화) 목록을 최근 대화 순으로 돌려준다.

**Response** `200 OK`

```json
[
  {
    "chat_id": "3f2b8c1e-7a4d-4e9b-9c2a-1d5e6f7a8b9c",
    "title": "파이썬 리스트 정렬 어떻게 해?",
    "updated_at": "2026-11-22 10:15:03"
  },
  {
    "chat_id": "9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d",
    "title": "제주도 3박 4일 일정",
    "updated_at": "2026-11-21 18:02:41"
  }
]
```

### 특정 대화 조회

`GET /chat/{chat_id}`

대화의 메시지 전체를 오래된 순으로 돌려준다. 제목 등 대화 정보는 대화 목록(`GET /chats`)에서 받는다.

**Response** `200 OK`

```json
{
  "chat_id": "3f2b8c1e-7a4d-4e9b-9c2a-1d5e6f7a8b9c",
  "messages": [
    {
      "id": 1,
      "role": "user",
      "content": "파이썬 리스트 정렬 어떻게 해?",
      "created_at": "2026-11-22 10:15:00"
    },
    {
      "id": 2,
      "role": "assistant",
      "content": "sorted() 함수를 쓰면 돼요.",
      "created_at": "2026-11-22 10:15:03"
    }
  ]
}
```

- `role`은 `"user"` 또는 `"assistant"`다.
- 없는 대화이거나 본인 대화가 아니면 `404 Not Found`를 돌려준다.

### 메시지 전송

`POST /chat/{chat_id}/message`

기존 대화에 메시지를 보내고 AI 답변을 받는다.

**Request**

```json
{
  "user_message": "역순으로 정렬하려면?"
}
```

**Response** `200 OK`

```json
{
  "chat_id": "3f2b8c1e-7a4d-4e9b-9c2a-1d5e6f7a8b9c",
  "answer": "sorted(리스트, reverse=True)를 쓰면 돼요."
}
```

### 대화 삭제

`DELETE /chat/{chat_id}`

대화와 그 안의 메시지를 모두 삭제한다.

**Response** `204 No Content` (본문 없음)

## 프로젝트

### 프로젝트 조회

`GET /projects`

프로젝트 목록을 최근 수정 순으로 돌려준다. 각 프로젝트에 속한 대화 목록(`chats`)을 최근 대화 순으로 함께 담는다.

**Response** `200 OK`

```json
[
  {
    "project_id": "b1c2d3e4-f5a6-4b7c-8d9e-0f1a2b3c4d5e",
    "project_name": "졸업 프로젝트",
    "project_description": "LangGraph 기반 에이전트 만들기",
    "updated_at": "2026-11-22 09:30:00",
    "chats": [
      {
        "chat_id": "7c6d5e4f-3a2b-4c1d-9e8f-7a6b5c4d3e2f",
        "title": "노드를 어떻게 나누면 좋을까?",
        "updated_at": "2026-11-22 11:00:03"
      }
    ]
  },
  {
    "project_id": "c2d3e4f5-a6b7-4c8d-9e0f-1a2b3c4d5e6f",
    "project_name": "여행 계획",
    "project_description": "",
    "updated_at": "2026-11-20 14:00:00",
    "chats": []
  }
]
```

- 대화가 없는 프로젝트는 `chats`가 빈 배열 `[]`이다.

### 프로젝트 생성

`POST /project`

**Request**

```json
{
  "project_name": "졸업 프로젝트",
  "project_description": "LangGraph 기반 에이전트 만들기",
  "project_guideline": "답변은 한국어로, 코드 예시는 Python으로 해줘."
}
```

- `project_guideline`은 이 프로젝트 안의 대화에서 시스템 프롬프트로 사용한다.

**Response** `201 Created`

```json
{
  "project_id": "b1c2d3e4-f5a6-4b7c-8d9e-0f1a2b3c4d5e",
  "project_name": "졸업 프로젝트",
  "project_description": "LangGraph 기반 에이전트 만들기",
  "project_guideline": "답변은 한국어로, 코드 예시는 Python으로 해줘."
}
```

- `project_id`는 서버가 만든다. 요청에는 넣지 않는다.

### 프로젝트 메시지 조회

`GET /project/{project_id}`

프로젝트 안의 모든 대화의 메시지를 한 배열로 돌려준다. 대화별(`chat_id`)로 묶고, 대화 안에서는 오래된 순으로 정렬한다.

**Response** `200 OK`

```json
[
  {
    "chat_id": "7c6d5e4f-3a2b-4c1d-9e8f-7a6b5c4d3e2f",
    "id": 1,
    "role": "user",
    "content": "노드를 어떻게 나누면 좋을까?",
    "created_at": "2026-11-22 11:00:00"
  },
  {
    "chat_id": "7c6d5e4f-3a2b-4c1d-9e8f-7a6b5c4d3e2f",
    "id": 2,
    "role": "assistant",
    "content": "라우터, 단일 에이전트, 플래너로 나누는 걸 추천해요.",
    "created_at": "2026-11-22 11:00:03"
  }
]
```

- 대화가 없는 프로젝트면 빈 배열 `[]`을 돌려준다.
- 없는 프로젝트이거나 본인 프로젝트가 아니면 `404 Not Found`를 돌려준다.

### 프로젝트에서 대화 생성

`POST /project/{project_id}/chat`

프로젝트 안에 새 대화를 만들고 AI 답변을 받는다. 프로젝트 정보(가이드라인 포함)를 에이전트에 함께 전달한다.

**Request**

```json
{
  "user_message": "노드를 어떻게 나누면 좋을까?"
}
```

**Response** `201 Created`

```json
{
  "chat_id": "7c6d5e4f-3a2b-4c1d-9e8f-7a6b5c4d3e2f",
  "project_id": "b1c2d3e4-f5a6-4b7c-8d9e-0f1a2b3c4d5e",
  "title": "노드를 어떻게 나누면 좋을까?",
  "answer": "라우터, 단일 에이전트, 플래너로 나누는 걸 추천해요."
}
```

- `title`은 에이전트가 첫 질문을 보고 지은 제목이다.
- 없는 프로젝트이거나 본인 프로젝트가 아니면 `404 Not Found`를 돌려준다.

### 프로젝트에서 대화

`POST /project/{project_id}/{chat_id}/message`

프로젝트 안의 기존 대화에 메시지를 보내고 AI 답변을 받는다.

**Request**

```json
{
  "user_message": "플래너 노드는 어떻게 만들어?"
}
```

**Response** `200 OK`

```json
{
  "chat_id": "7c6d5e4f-3a2b-4c1d-9e8f-7a6b5c4d3e2f",
  "answer": "작업을 단계별로 나누는 프롬프트를 먼저 정하면 돼요."
}
```

- 대화가 이 프로젝트에 속하지 않거나 본인 것이 아니면 `404 Not Found`를 돌려준다.

### 프로젝트 삭제

`DELETE /project/{project_id}`

프로젝트와 그 안의 대화, 메시지를 모두 삭제한다.

**Response** `204 No Content` (본문 없음)

- 없는 프로젝트이거나 본인 프로젝트가 아니면 `404 Not Found`를 돌려준다.
