# DB 스키마

- 로그인 기능은 아직 구현하지 않지만, 있다고 가정하고 `users` 테이블을 둔다.
- 일반 대화와 프로젝트 대화는 하나의 `chats` 테이블에 저장하고, `project_id`로 구분한다 (NULL이면 일반 대화).
- `chats.id`는 LangGraph의 `thread_id`로 그대로 사용한다.
- `messages`에는 화면에 보여줄 user / assistant 메시지만 저장한다. 에이전트 내부 상태(라우터 판단 결과 등)는 LangGraph checkpointer가 따로 관리한다.

## ERD

```mermaid
erDiagram
    direction LR
    users ||--o{ projects : owns
    users ||--o{ chats : owns
    projects |o--o{ chats : contains
    chats ||--o{ messages : has
    users ||--o{ messages : writes

    users {
        id text PK
        email text UK
        password_hash text
        name text
        created_at timestamp
    }
    projects {
        id text PK
        user_id text FK
        name text
        description text
        guideline text
        created_at timestamp
        updated_at timestamp
    }
    chats {
        id text PK
        user_id text FK
        project_id text FK
        title text
        created_at timestamp
        updated_at timestamp
    }
    messages {
        id integer PK
        chat_id text FK
        user_id text FK
        role text
        content text
        created_at timestamp
    }
```

## 테이블

### users

| 컬럼            | 타입        | 제약                    | 설명                      |
| ------------- | --------- | --------------------- | ----------------------- |
| id            | TEXT      | PK                    | UUID                    |
| email         | TEXT      | NOT NULL, UNIQUE      | 로그인 ID                  |
| password_hash | TEXT      |                       | 비밀번호 해시. 소셜 로그인만 쓰면 NULL |
| name          | TEXT      | NOT NULL              | 화면 표시 이름                |
| created_at    | TIMESTAMP | NOT NULL, DEFAULT now |                         |

### projects

| 컬럼          | 타입        | 제약                                      | 설명                                  |
| ----------- | --------- | --------------------------------------- | ----------------------------------- |
| id          | TEXT      | PK                                      | UUID                                |
| user_id     | TEXT      | NOT NULL, FK → users.id, ON DELETE CASCADE |                                  |
| name        | TEXT      | NOT NULL                                | `project_name`                      |
| description | TEXT      |                                         | `project_description`               |
| guideline   | TEXT      |                                         | `project_guideline`. 프로젝트 대화의 시스템 프롬프트로 사용 |
| created_at  | TIMESTAMP | NOT NULL, DEFAULT now                   |                                     |
| updated_at  | TIMESTAMP | NOT NULL, DEFAULT now                   |                                     |

### chats

| 컬럼         | 타입        | 제약                                         | 설명                     |
| ---------- | --------- | ------------------------------------------ | ---------------------- |
| id         | TEXT      | PK                                         | UUID. LangGraph `thread_id` |
| user_id    | TEXT      | NOT NULL, FK → users.id, ON DELETE CASCADE |                        |
| project_id | TEXT      | FK → projects.id, ON DELETE CASCADE        | NULL이면 일반 대화           |
| title      | TEXT      | NOT NULL                                   | 대화 목록에 보일 제목 (첫 메시지로 생성) |
| created_at | TIMESTAMP | NOT NULL, DEFAULT now                      |                        |
| updated_at | TIMESTAMP | NOT NULL, DEFAULT now                      | 마지막 메시지 시각. 목록 정렬용     |

### messages

| 컬럼         | 타입        | 제약                                          | 설명                  |
| ---------- | --------- | ------------------------------------------- | ------------------- |
| id         | INTEGER   | PK, AUTOINCREMENT                           | 대화 안의 순서로도 사용       |
| chat_id    | TEXT      | NOT NULL, FK → chats.id, ON DELETE CASCADE  |                     |
| user_id    | TEXT      | NOT NULL, FK → users.id, ON DELETE CASCADE  | `chats.user_id`와 같은 값. 메시지 조회 시 본인 확인을 쿼리 하나로 하기 위해 중복 저장(비정규화) |
| role       | TEXT      | NOT NULL, `'user'` 또는 `'assistant'`         |                     |
| content    | TEXT      | NOT NULL                                    |                     |
| created_at | TIMESTAMP | NOT NULL, DEFAULT now                       |                     |

## SQL (SQLite 기준)

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE users (
    id            TEXT PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT,
    name          TEXT NOT NULL,
    created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE projects (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name        TEXT NOT NULL,
    description TEXT,
    guideline   TEXT,
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_projects_user ON projects (user_id, updated_at DESC);

CREATE TABLE chats (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    project_id  TEXT REFERENCES projects(id) ON DELETE CASCADE,
    title       TEXT NOT NULL,
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_chats_user_project ON chats (user_id, project_id, updated_at DESC);

CREATE TABLE messages (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id     TEXT NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role        TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content     TEXT NOT NULL,
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_messages_chat ON messages (chat_id, id);
```

## API ↔ 테이블 매핑

| API                                          | 사용하는 테이블                                 |
| -------------------------------------------- | ---------------------------------------- |
| POST /chats                                  | chats INSERT, messages INSERT (user, assistant) |
| GET /chats                                   | chats (`user_id = ?` AND `project_id IS NULL`) |
| GET /chat/{chat_id}                          | messages (`chat_id = ?` AND `user_id = ?`) |
| POST /chat/{chat_id}/message                 | messages INSERT, chats.updated_at 갱신       |
| DELETE /chat/{chat_id}                       | chats DELETE (messages CASCADE) + checkpointer `delete_thread` |
| GET /projects                                | projects (`user_id = ?`) LEFT JOIN chats (`project_id`) |
| POST /project                                | projects INSERT                          |
| GET /project/{project_id}                    | projects (존재 확인) + messages (`chat_id IN (chats WHERE project_id = ?)`) |
| POST /project/{project_id}/chat              | projects (가이드라인 조회), chats INSERT (project_id 지정), messages INSERT |
| POST /project/{project_id}/{chat_id}/message | projects + chats (소속 확인), messages INSERT, chats.updated_at 갱신 |
| DELETE /project/{project_id}                 | projects DELETE (chats, messages CASCADE) + 각 chat의 checkpointer `delete_thread` |

## 참고

- SQLite는 연결할 때마다 `PRAGMA foreign_keys = ON;`을 실행해야 CASCADE가 동작한다.
- 대화를 삭제할 때 DB의 CASCADE는 checkpointer 데이터까지 지우지 않으므로, `checkpointer.delete_thread(chat_id)`를 따로 호출해야 한다.
