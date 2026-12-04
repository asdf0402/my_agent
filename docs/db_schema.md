# DB 스키마

> 프로젝트 관리 기능을 위한 새 설계안이다. 백엔드 코드(`src/backend`)는 아직 이전 스키마(`projects.user_id`)를 쓰고 있어 반영이 필요하다.

- 로그인 기능은 아직 구현하지 않지만, 있다고 가정하고 `users` 테이블을 둔다.
- 프로젝트는 여러 사람이 함께 쓴다. 누가 어떤 프로젝트에 속하고 무엇을 할 수 있는지는 `project_members` 한 곳에서만 정한다.
- 일반 대화와 프로젝트 대화는 하나의 `chats` 테이블에 저장하고, `project_id`로 구분한다 (NULL이면 일반 대화).
- AI 대화는 **개인 대화**다. 같은 프로젝트 멤버라도 다른 사람의 대화는 볼 수 없다 (`chats.user_id`로 거른다).
- `chats.id`는 LangGraph의 `thread_id`로 그대로 사용한다.
- `messages`에는 화면에 보여줄 user / assistant 메시지만 저장한다. 에이전트 내부 상태(라우터 판단 결과 등)는 LangGraph checkpointer가 따로 관리한다.
- 화면 탭과 테이블은 1:1로 대응한다.

| 화면 탭 | 테이블 |
| --- | --- |
| 간트차트, 업무 | `tasks` (같은 데이터를 두 가지로 보여줌) |
| 문서·결정사항 | `rag_sources` |
| 이슈·위험 | `project_issues` |
| 진행 보고 | `project_reports` |

## ERD

![ERD](erd.svg)

- 선 끝이 세 갈래(까마귀발)인 쪽이 N, 짧은 가로줄이 있는 쪽이 1이다.
- 한 선이 FK 두 개를 함께 나타내는 곳이 있다: `담당·생성`(`tasks.assignee_id`, `created_by`), `담당·작성`(`project_issues.owner_id`, `created_by`).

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

| 컬럼          | 타입        | 제약                    | 설명                                  |
| ----------- | --------- | --------------------- | ----------------------------------- |
| id          | TEXT      | PK                    | UUID                                |
| name        | TEXT      | NOT NULL              | 프로젝트 이름                             |
| description | TEXT      |                       | 프로젝트 설명                             |
| guideline   | TEXT      |                       | 프로젝트 대화의 시스템 프롬프트로 사용               |
| status      | TEXT      | NOT NULL, DEFAULT `'planning'` | 진행 단계: `planning` / `active` / `on_hold` / `done` / `archived` |
| health      | TEXT      | NOT NULL, DEFAULT `'on_track'` | 건강도: `on_track` / `at_risk` / `off_track` |
| start_date  | DATE      |                       | 시작일                                 |
| due_date    | DATE      |                       | 마감일                                 |
| created_at  | TIMESTAMP | NOT NULL, DEFAULT now |                                     |
| updated_at  | TIMESTAMP | NOT NULL, DEFAULT now |                                     |

- 진행률은 저장하지 않고 `tasks`에서 매번 계산한다 (완료 수 ÷ 전체 수).
- 만든 사람은 따로 저장하지 않는다. 프로젝트를 만들면 만든 사람을 `project_members`에 관리자 역할로 함께 넣는다.

### project_members

| 컬럼         | 타입        | 제약                                            | 설명               |
| ---------- | --------- | --------------------------------------------- | ---------------- |
| project_id | TEXT      | PK, FK → projects.id, ON DELETE CASCADE       |                  |
| user_id    | TEXT      | PK, FK → users.id, ON DELETE CASCADE          |                  |
| role       | TEXT      | NOT NULL                                      | 권한. 값은 권한 코드를 짤 때 정한다 (예: PM, 멤버, 보기 전용) |
| joined_at  | TIMESTAMP | NOT NULL, DEFAULT now                         |                  |

- 모든 프로젝트 API는 "이 사용자가 이 프로젝트의 멤버인가"를 먼저 확인한다. RAG 검색 권한도 여기서 정해진다.

### tasks

| 컬럼           | 타입        | 제약                                         | 설명                              |
| ------------ | --------- | ------------------------------------------ | ------------------------------- |
| id           | TEXT      | PK                                         | UUID                            |
| project_id   | TEXT      | NOT NULL, FK → projects.id, ON DELETE CASCADE |                             |
| title        | TEXT      | NOT NULL                                   | 업무 이름                           |
| description  | TEXT      |                                            | 설명                              |
| criteria     | TEXT      |                                            | 완료 기준                           |
| blocker      | TEXT      |                                            | 진행을 막는 요인                       |
| status       | TEXT      | NOT NULL, DEFAULT `'todo'`                 | `todo` / `doing` / `done`       |
| priority     | TEXT      | NOT NULL, DEFAULT `'normal'`               | `high` / `normal` / `low`       |
| assignee_id  | TEXT      | FK → users.id, ON DELETE SET NULL          | 담당자. NULL이면 미지정                 |
| start_date   | DATE      |                                            | 시작일 (간트차트)                      |
| due_date     | DATE      |                                            | 마감일                             |
| source_type  | TEXT      |                                            | 출처 종류: `manual` / `chat` / `mail` 등. AI가 뽑은 업무의 근거 |
| source_id    | TEXT      |                                            | 출처의 id                          |
| created_by   | TEXT      | FK → users.id, ON DELETE SET NULL          | 등록한 사람                          |
| created_at   | TIMESTAMP | NOT NULL, DEFAULT now                      |                                 |
| updated_at   | TIMESTAMP | NOT NULL, DEFAULT now                      |                                 |
| completed_at | TIMESTAMP |                                            | 실제 완료 시각 (지연 분석용)               |

- `source_type` + `source_id`는 여러 테이블을 가리킬 수 있어 FK를 걸 수 없다. 원본이 지워져도 DB가 막아 주지 않으므로 코드에서 확인한다.
- 출처가 개인 AI 대화(`chat`)이면, 다른 멤버에게는 "개인 AI 대화에서 생성됨"으로만 보여 준다.

### project_issues

| 컬럼          | 타입        | 제약                                         | 설명                              |
| ----------- | --------- | ------------------------------------------ | ------------------------------- |
| id          | TEXT      | PK                                         | UUID                            |
| project_id  | TEXT      | NOT NULL, FK → projects.id, ON DELETE CASCADE |                             |
| type        | TEXT      | NOT NULL                                   | `issue`(이미 생긴 문제) / `risk`(생길 수 있는 문제) |
| title       | TEXT      | NOT NULL                                   |                                 |
| description | TEXT      |                                            | 무슨 문제인지                         |
| response    | TEXT      |                                            | 대응 계획                           |
| status      | TEXT      | NOT NULL, DEFAULT `'open'`                 | `open` / `doing` / `resolved`   |
| priority    | TEXT      | NOT NULL, DEFAULT `'normal'`               | `high` / `normal` / `low`       |
| owner_id    | TEXT      | FK → users.id, ON DELETE SET NULL          | 대응 담당자                          |
| due_date    | DATE      |                                            | 대응 기한                           |
| task_id     | TEXT      | FK → tasks.id, ON DELETE SET NULL          | 관련 업무                           |
| created_by  | TEXT      | FK → users.id, ON DELETE SET NULL          | 작성자                             |
| created_at  | TIMESTAMP | NOT NULL, DEFAULT now                      |                                 |
| updated_at  | TIMESTAMP | NOT NULL, DEFAULT now                      |                                 |
| resolved_at | TIMESTAMP |                                            | 해결 시각 (해결까지 걸린 기간 계산용)          |

### project_reports

| 컬럼           | 타입        | 제약                                         | 설명                       |
| ------------ | --------- | ------------------------------------------ | ------------------------ |
| id           | TEXT      | PK                                         | UUID                     |
| project_id   | TEXT      | NOT NULL, FK → projects.id, ON DELETE CASCADE |                      |
| period_start | DATE      | NOT NULL                                   | 보고 기간 시작                 |
| period_end   | DATE      | NOT NULL                                   | 보고 기간 끝                  |
| accomplished | TEXT      |                                            | 완료한 일                    |
| delays       | TEXT      |                                            | 지연 사항                    |
| next_steps   | TEXT      |                                            | 다음 계획                    |
| tasks_total  | INTEGER   | NOT NULL                                   | 보고 시점의 전체 업무 수           |
| tasks_done   | INTEGER   | NOT NULL                                   | 보고 시점의 완료 업무 수           |
| created_by   | TEXT      | FK → users.id, ON DELETE SET NULL          | 작성자                      |
| created_at   | TIMESTAMP | NOT NULL, DEFAULT now                      |                          |

- 업무 수는 계속 바뀌므로 보고를 쓴 시점의 숫자를 남긴다. 보고끼리 진행률을 비교할 때 쓴다.
- 프로젝트 상태(건강도)는 `projects.health` 한 곳에만 둔다.

### rag_sources

프로젝트 전용 RAG에 **어떤 문서를 넣었는지** 확인하는 목록이다. 문서를 자른 조각과 벡터는 벡터 DB에 저장한다.

| 컬럼          | 타입        | 제약                                         | 설명                                   |
| ----------- | --------- | ------------------------------------------ | ------------------------------------ |
| id          | TEXT      | PK                                         | UUID. 벡터 DB 조각의 `source_id`와 같은 값    |
| project_id  | TEXT      | NOT NULL, FK → projects.id, ON DELETE CASCADE |                                  |
| title       | TEXT      | NOT NULL                                   | 화면에 보일 문서 이름                         |
| source_type | TEXT      | NOT NULL                                   | `file` / `meeting` / `decision` / `mail` 등 |
| source_id   | TEXT      |                                            | 다른 테이블에서 온 문서면 그 id (메일 등)          |
| uri         | TEXT      |                                            | 원본 파일 경로나 링크. 다시 임베딩하거나 원본을 보여줄 때 사용 |
| status      | TEXT      | NOT NULL, DEFAULT `'pending'`              | `pending` / `indexed` / `failed`: 벡터 DB에 제대로 들어갔는지 |
| created_by  | TEXT      | FK → users.id, ON DELETE SET NULL          | 올린 사람                                |
| created_at  | TIMESTAMP | NOT NULL, DEFAULT now                      |                                      |

### chats

| 컬럼         | 타입        | 제약                                         | 설명                     |
| ---------- | --------- | ------------------------------------------ | ---------------------- |
| id         | TEXT      | PK                                         | UUID. LangGraph `thread_id` |
| user_id    | TEXT      | NOT NULL, FK → users.id, ON DELETE CASCADE | 대화 주인 (개인 대화)          |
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

## 벡터 DB (프로젝트 전용 RAG)

- 조각마다 메타데이터로 `project_id`, `source_id`(= `rag_sources.id`)를 붙인다.
- 검색은 반드시 `project_id`로 먼저 거른다. 검색 함수는 `project_id` 없이 호출할 수 없게 만든다.
- 문서를 지울 때는 벡터 DB에서 `source_id`로 조각을 지우고, `rag_sources`에서 그 줄을 지운다.
- 프로젝트를 지울 때는 벡터 DB에서 `project_id`로 조각을 모두 지운다 (DB CASCADE는 벡터 DB까지 지우지 않는다).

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
    name        TEXT NOT NULL,
    description TEXT,
    guideline   TEXT,
    status      TEXT NOT NULL DEFAULT 'planning'
                CHECK (status IN ('planning', 'active', 'on_hold', 'done', 'archived')),
    health      TEXT NOT NULL DEFAULT 'on_track'
                CHECK (health IN ('on_track', 'at_risk', 'off_track')),
    start_date  DATE,
    due_date    DATE,
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE project_members (
    project_id  TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role        TEXT NOT NULL,
    joined_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (project_id, user_id)
);
CREATE INDEX idx_project_members_user ON project_members (user_id);

CREATE TABLE tasks (
    id           TEXT PRIMARY KEY,
    project_id   TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title        TEXT NOT NULL,
    description  TEXT,
    criteria     TEXT,
    blocker      TEXT,
    status       TEXT NOT NULL DEFAULT 'todo' CHECK (status IN ('todo', 'doing', 'done')),
    priority     TEXT NOT NULL DEFAULT 'normal' CHECK (priority IN ('high', 'normal', 'low')),
    assignee_id  TEXT REFERENCES users(id) ON DELETE SET NULL,
    start_date   DATE,
    due_date     DATE,
    source_type  TEXT,
    source_id    TEXT,
    created_by   TEXT REFERENCES users(id) ON DELETE SET NULL,
    created_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);
CREATE INDEX idx_tasks_project ON tasks (project_id, status, due_date);
CREATE INDEX idx_tasks_assignee ON tasks (assignee_id);

CREATE TABLE project_issues (
    id          TEXT PRIMARY KEY,
    project_id  TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    type        TEXT NOT NULL CHECK (type IN ('issue', 'risk')),
    title       TEXT NOT NULL,
    description TEXT,
    response    TEXT,
    status      TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'doing', 'resolved')),
    priority    TEXT NOT NULL DEFAULT 'normal' CHECK (priority IN ('high', 'normal', 'low')),
    owner_id    TEXT REFERENCES users(id) ON DELETE SET NULL,
    due_date    DATE,
    task_id     TEXT REFERENCES tasks(id) ON DELETE SET NULL,
    created_by  TEXT REFERENCES users(id) ON DELETE SET NULL,
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP
);
CREATE INDEX idx_project_issues_project ON project_issues (project_id, status);

CREATE TABLE project_reports (
    id           TEXT PRIMARY KEY,
    project_id   TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    period_start DATE NOT NULL,
    period_end   DATE NOT NULL,
    accomplished TEXT,
    delays       TEXT,
    next_steps   TEXT,
    tasks_total  INTEGER NOT NULL,
    tasks_done   INTEGER NOT NULL,
    created_by   TEXT REFERENCES users(id) ON DELETE SET NULL,
    created_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_project_reports_project ON project_reports (project_id, period_end DESC);

CREATE TABLE rag_sources (
    id          TEXT PRIMARY KEY,
    project_id  TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title       TEXT NOT NULL,
    source_type TEXT NOT NULL,
    source_id   TEXT,
    uri         TEXT,
    status      TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'indexed', 'failed')),
    created_by  TEXT REFERENCES users(id) ON DELETE SET NULL,
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_rag_sources_project ON rag_sources (project_id);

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

기존 API를 새 스키마에 맞춘 것이다. 업무·이슈·보고·문서 API는 아직 없다.

| API                                          | 사용하는 테이블                                 |
| -------------------------------------------- | ---------------------------------------- |
| POST /chats                                  | chats INSERT, messages INSERT (user, assistant) |
| GET /chats                                   | chats (`user_id = ?` AND `project_id IS NULL`) |
| GET /chat/{chat_id}                          | messages (`chat_id = ?` AND `user_id = ?`) |
| POST /chat/{chat_id}/message                 | messages INSERT, chats.updated_at 갱신       |
| DELETE /chat/{chat_id}                       | chats DELETE (messages CASCADE) + checkpointer `delete_thread` |
| GET /projects                                | project_members (`user_id = ?`) JOIN projects, LEFT JOIN chats (`project_id`, `user_id = ?`) |
| POST /project                                | projects INSERT, project_members INSERT (만든 사람을 관리자 역할로) |
| GET /project/{project_id}                    | project_members (멤버 확인) + messages (`chat_id IN (chats WHERE project_id = ? AND user_id = ?)`) |
| POST /project/{project_id}/chat              | project_members (멤버 확인), projects (가이드라인 조회), chats INSERT, messages INSERT |
| POST /project/{project_id}/{chat_id}/message | project_members (멤버 확인) + chats (소속·본인 확인), messages INSERT, chats.updated_at 갱신 |
| DELETE /project/{project_id}                 | project_members (권한 확인), projects DELETE (아래 테이블 모두 CASCADE) + 각 chat의 checkpointer `delete_thread` + 벡터 DB에서 `project_id` 조각 삭제 |

## 참고

- SQLite는 연결할 때마다 `PRAGMA foreign_keys = ON;`을 실행해야 CASCADE와 SET NULL이 동작한다.
- 대화를 삭제할 때 DB의 CASCADE는 checkpointer 데이터까지 지우지 않으므로, `checkpointer.delete_thread(chat_id)`를 따로 호출해야 한다.
- ERD 그림(`erd.svg`)은 스크립트로 만들었다. 테이블이 바뀌면 그림도 다시 만들어야 한다.
