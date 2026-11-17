
### 인증

| 기능    | Method | Endpoint      | 설명              |
| ----- | ------ | ------------- | --------------- |
| 로그인   | POST   | /auth/login   | 사용자 로그인         |
| 로그아웃  | POST   | /auth/logout  | 사용자 로그아웃        |
| 토큰 갱신 | POST   | /auth/refresh | Access Token 갱신 |

### 대화

| 기능       | Method | Endpoint                  | 설명           |
| -------- | ------ | ------------------------- | ------------ |
| 대화 생성    | POST   | /chats                    | 새로운 대화 생성    |
| 대화 목록 조회 | GET    | /chats                    | 사용자 대화 목록 조회 |
| 대화 조회    | GET    | /chats/{chat_id}          | 특정 대화 조회     |
| 메시지 전송   | POST   | /chats/{chat_id}/messages | 메시지 전송       |
| 대화 삭제    | DELETE | /chats/{chat_id}          | 대화 삭제        |
