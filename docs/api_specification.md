
### 대화

| 기능       | Method | Endpoint                | JSON |
| -------- | ------ | ----------------------- | ---- |
| 대화 생성    | POST   | /chats                  |      |
| 대화 목록 조회 | GET    | /chats                  |      |
| 특정 대화 조회 | GET    | /chat/{chat_id}         |      |
| 메시지 전송   | POST   | /chat/{chat_id}/message |      |
| 대화 삭제    | DELETE | /chat/{chat_id}         |      |


### 프로젝트

| 기능            | Method | Endpoint                                |
| ------------- | ------ | --------------------------------------- |
| 프로젝트 조회       | GET    | /projects                               |
| 프로젝트 생성       | POST   | /project                                |
| 특정 프로젝트 대화 조회 | GET    | /project/chat-list/{project_id}         |
| 프로젝트에서 대화 생성  | POST   | /project/{project_id}/chat              |
| 프로젝트에서 대화     | POST   | /project/{project_id}/{chat_id}/message |
| 프로젝트 삭제       | DELETE | /project/{project_id}                   |
