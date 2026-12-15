# DB 스키마 점검 (2026-12-15)

> 대상: `docs(progent)/db_schema.md`의 SQL 13개 테이블. SQLite로 실제 실행해 확인했다.
> 🔴 지금 고쳐야 함 · 🟡 백엔드 만들기 전에 · 🟢 기능이 생길 때

## 🔴 지금 고쳐야 함

### 1. 회사를 지우면 직원 계정이 같이 지워진다
`users.organization_id ... ON DELETE CASCADE` 때문에 회사 삭제 = 그 회사 직원 **계정 삭제**다. 계정은 회사와 별개로 남아야 한다 (다른 회사로 옮기거나 다시 가입할 수 있어야 함).
- 수정: `ON DELETE SET NULL`

### 2. 다른 프로젝트·다른 회사 데이터를 가리켜도 DB가 막지 않는다
멀티테넌트 서비스에서 가장 위험한 종류의 버그다. 지금은 아래가 전부 허용된다.
- `board_posts.task_id`가 **다른 프로젝트의 업무**를 가리킴
- `todos.task_id`의 업무가 `todos.project_id`와 다른 프로젝트
- `tasks.assignee_id`, `board_posts.owner_id`가 **프로젝트 멤버가 아닌 사람**, 심지어 다른 회사 사람
- `project_members`에 **다른 회사 사람**을 넣음

수정:
- 업무 참조는 복합 FK로 막는다: `tasks`에 `UNIQUE (id, project_id)`를 두고, `board_posts (task_id, project_id) REFERENCES tasks (id, project_id)`. todos도 같은 방식.
- 담당자는 복합 FK `(project_id, assignee_id) REFERENCES project_members (project_id, user_id)`로 "멤버만 담당 가능"을 DB에서 보장한다. 멤버가 빠지면 `ON DELETE SET NULL`이 걸리도록 한다 (PostgreSQL은 `SET NULL (assignee_id)`처럼 컬럼 지정 가능).
- 회사 경계(`project_members`의 사람이 같은 회사인지)는 FK로 막기 어렵다. 멤버 추가 코드 한 곳에서만 검사하고, 문서에 명시한다.

### 3. 권한 전체가 `role = 'PM'` 문자열에 달려 있는데 값 제한이 없다
회사 관리자까지 이 값으로 판단하기로 했다. `'pm'`, `'PM '` 하나만 잘못 들어가도 관리자가 사라진다.
- 수정: `role TEXT NOT NULL CHECK (role IN ('PM', 'member', 'viewer'))`. 값 목록을 지금 확정한다.

### 4. 게시판 카테고리와 상태가 어긋날 수 있다
이슈인데 status가 NULL, 공지인데 status가 'open'인 줄이 들어간다.
- 수정: `CHECK ((category IN ('issue', 'risk')) = (status IS NOT NULL))`
- `resolved_at`도 `status = 'resolved'`일 때만 값이 있게 CHECK.

### 5. `updated_at`이 실제로는 갱신되지 않는다
`DEFAULT CURRENT_TIMESTAMP`는 INSERT 때만 동작한다. 지금 상태로는 모든 `updated_at`이 생성 시각에 멈춰 있고, "최근 수정 순" 정렬(`GET /projects`, 대화 목록)이 틀린다.
- 수정: 테이블마다 `AFTER UPDATE` 트리거, 또는 ORM에서 일괄 처리. 어느 쪽인지 문서에 정한다.
- `organizations`, `documents`, `todos`에는 `updated_at` 자체가 없다. 통일한다.

## 🟡 백엔드 만들기 전에

### 6. 계정을 진짜로 지우면 안 된다 (soft delete)
B2B에서 퇴사자 계정을 DELETE하면 그 사람이 쓴 메시지·대화가 CASCADE로 사라지고, 글·업무의 작성자가 전부 NULL("알 수 없음")이 된다. 회사 입장에서 기록이 증발한다.
- 수정: `users.deactivated_at` 추가. 퇴사·탈퇴는 비활성화로 처리하고 로그인만 막는다.
- 같은 이유로 퇴사자의 개인 AI 대화를 회사가 볼 수 있는지/지우는지 정책을 정해야 한다 (개인 대화로 정의했으므로 "회사도 못 본다"가 일관적이다).

### 7. 다형 참조(notifications.target_id) 정리를 코드에 맡기지 말 것
"업무를 지울 때 알림도 코드에서 지운다"는 반드시 빠뜨리는 곳이 생긴다.
- 수정: `tasks`, `board_posts`, `documents`에 `AFTER DELETE` 트리거로 해당 알림 삭제. 코드 부담이 0이 된다.

### 8. 알림이 쌓이기만 한다
같은 업무가 하루에 10번 수정되면 같은 사람에게 알림 10줄이 생긴다. 회사 공지는 직원 수만큼 줄이 생긴다 (직원 500명 → 공지 하나에 500줄).
- 수정: `UNIQUE (user_id, target_type, target_id)`로 대상당 한 줄만 두고, 새 이벤트는 `event`·`actor_id`·`created_at`을 덮어쓴다 (UPSERT).
- `target_type`에 `project`(프로젝트에 초대됨), `join_request`(PM에게 가는 참가 요청 알림)가 빠져 있다.

### 9. 날짜·시간대
- `todos.todo_date`의 "오늘"은 사용자 시간대에 따라 다르다. 시간대 정보가 어디에도 없다.
- 수정: `organizations.timezone` (기본 `'Asia/Seoul'`). 타임스탬프는 전부 UTC로 저장한다고 명시. PostgreSQL에서는 `TIMESTAMPTZ`.
- `projects`, `tasks`에 `CHECK (start_date <= due_date)`.
- `todos`: `CHECK (is_done = (completed_at IS NOT NULL))`. 두 값이 어긋나는 상태를 막는다.

### 10. 회사 사칭과 검색
회사 이름에 UNIQUE가 없고 누구나 회사를 만들 수 있다. 누군가 "삼성전자"를 먼저 만들면 진짜 직원들이 그쪽에 참가 요청을 보낸다.
- 수정: `organizations.email_domain` (예: `samsung.com`). 같은 도메인 메일 사용자에게만 검색되게 하거나, 도메인이 같으면 자동 수락. 도메인 소유 확인은 나중에.

### 11. 이메일 중복
`email UNIQUE`는 대소문자를 구분한다. `Kim@a.com`과 `kim@a.com`이 서로 다른 계정이 된다.
- 수정: 저장 전에 소문자로 정규화 + SQLite `COLLATE NOCASE` / PostgreSQL `citext` 또는 `UNIQUE (lower(email))`.

### 12. 로그인 테이블
ToDoList 3번(로그인 구현)에 필요한데 아직 없다.
- 소셜 로그인을 쓸 계획이면 `user_identities (user_id, provider, provider_user_id)`. `password_hash`가 NULL 가능한 이유가 이것이다.
- 세션/리프레시 토큰 저장 방식(`sessions` 테이블 vs JWT만) 결정.

### 13. 빠진 인덱스
SQLite는 FK에 인덱스를 자동으로 만들지 않는다. 부모 행을 지울 때(CASCADE/SET NULL) 자식 테이블을 통째로 훑는다.
- 업무 삭제 시: `board_posts (task_id)`, `todos (task_id)`
- 사용자 비활성화·조회: `tasks (assignee_id, status, due_date)` ("내 업무" 화면), `organization_join_requests (user_id)`
- 고정 공지: `board_posts (project_id) WHERE is_pinned = 1`
- 문서 색인 작업 큐: `documents (status) WHERE status = 'pending'`

### 14. SQL을 PostgreSQL로 바로 쓸 것
ToDoList 다음 단계가 PostgreSQL 전환이다. SQLite로 다듬은 뒤 다시 옮기면 두 번 일한다.
- `TEXT` id → `UUID`, `TIMESTAMP` → `TIMESTAMPTZ`, `BOOLEAN DEFAULT 0` → `DEFAULT false`, `AUTOINCREMENT` → `GENERATED ALWAYS AS IDENTITY`, CHECK 문자열 → 필요하면 `ENUM`.
- 회사 데이터 분리를 DB 수준에서 하려면 PostgreSQL Row Level Security도 선택지.

### 15. 문서 하단 "API ↔ 테이블 매핑"이 낡았다
조직 개념이 없을 때 쓴 표다. `GET /projects`에 회사 필터, `POST /project`의 "관리자 역할"(→ PM), 회사 프로젝트 삭제 금지가 빠져 있다. API 명세서 고칠 때 같이 정리.

## 🟢 기능이 생길 때

| 항목 | 필요한 시점 | 내용 |
| --- | --- | --- |
| 변경 기록 `activity_log` | 지연 분석, "누가 마감일 바꿨지?" | `(project_id, actor_id, target_type, target_id, action, before, after, created_at)`. PM 도구에서 거의 반드시 요청받는 기능 |
| 업무 댓글 `task_comments`, `board_comments` | 협업 논의 | 지금은 대화할 곳이 게시판뿐 |
| 업무 선후 관계 `task_dependencies` | 간트에 화살표 | "A가 끝나야 B 시작" |
| 하위 업무 `tasks.parent_id` | 큰 업무 쪼개기 | |
| 문서 `content_hash`, `index_error`, `embedding_model` | 중복 업로드 방지, 색인 실패 원인 표시, 임베딩 모델 교체 시 재색인 대상 찾기 | |
| 건강도 기록 | 상태 추이 그래프 | `projects.health`는 현재 값만 있음. 주간 보고와 같이 쓰려면 기록이 필요 |
| 메일 테이블 | ToDoList 7번 | |
| 파일 용량 제한 | 업로드 | `CHECK (file_size > 0 AND file_size <= 52428800)` 등 |

## 잘 된 점 (유지)
- 권한을 `project_members` 한 곳으로 모은 것, 회사 관리자를 회사 프로젝트 PM으로 통일한 것.
- 진행률을 저장하지 않고 계산하는 것.
- 회사 프로젝트 하나를 부분 UNIQUE 인덱스로 보장한 것, 대기 중 참가 요청 하나를 같은 방식으로 보장한 것.
- 파일은 저장소에, DB에는 위치만 두는 것. RAG 검색에 `project_id` 필터를 강제하는 것.
- `messages.user_id` 비정규화를 이유와 함께 문서화한 것.

## 우선순위 제안
1. 🔴 1~5를 바로 반영 (테이블 구조 변화는 작고, 나중에 고치면 데이터 마이그레이션이 필요한 것들)
2. 🟡 14(PostgreSQL로 SQL 전환)를 하면서 6~13을 같이 넣기
3. 🟢는 기능 기획이 나올 때
