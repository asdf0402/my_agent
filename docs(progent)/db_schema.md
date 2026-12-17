	 DB 스키마

> DB는 **PostgreSQL 18 + pgvector**(Docker `pgvector/pgvector:pg18`)다. 실제로 실행되는 SQL은 `src/backend/data/postgresql/schema.sql`이고, 이 문서는 그 설명이다. 둘이 다르면 `schema.sql`이 맞다.
>
> 백엔드 코드(`src/backend/web`)는 아직 이전 SQLite 코드를 쓰고 있어 옮기는 중이다.

- 로그인은 이메일·비밀번호와 소셜 로그인(`user_identities`)을 함께 지원한다. access token은 짧게(15분) 쓰는 JWT라 저장하지 않고, refresh token만 `refresh_tokens`에 저장한다.
- 여러 회사가 함께 쓰는 서비스다. 사용자와 프로젝트는 모두 한 회사(`organizations`)에 속한다. 한 사람은 한 회사에만 속한다.
- 회사마다 **회사 프로젝트**가 하나 있다. 공지·사내 문서·업무를 다른 프로젝트처럼 관리하고, 사이드바 맨 위에 고정한다. 회사 프로젝트의 문서(RAG)는 그 회사의 모든 프로젝트 AI가 함께 참고한다.
- 프로젝트는 여러 사람이 함께 쓴다. 누가 어떤 프로젝트에 속하고 무엇을 할 수 있는지는 `project_members` 한 곳에서만 정한다.
- 일반 대화와 프로젝트 대화는 하나의 `chats` 테이블에 저장하고, `project_id`로 구분한다 (NULL이면 일반 대화).
- AI 대화는 **개인 대화**다. 같은 프로젝트 멤버라도 다른 사람의 대화는 볼 수 없다 (`chats.user_id`로 거른다).
- `chats.id`는 LangGraph의 `thread_id`로 그대로 사용한다.
- `messages`에는 화면에 보여줄 메시지(user / assistant / 메일 카드 / 브리핑 / 광고 카드)만 저장한다. 에이전트 내부 상태(라우터 판단 결과 등)는 LangGraph checkpointer가 따로 관리한다.
- 화면 탭과 테이블은 1:1로 대응한다.
- 이슈·위험·진행 보고는 따로 두지 않고 게시판(`board_posts`) 하나로 합쳐 `category`로 구분한다.
- 오늘의 할 일(`todos`)은 AI 대화처럼 **개인 목록**이다. 다른 멤버의 할 일은 볼 수 없다.
- 게시글·업무·문서의 안 읽음 표시는 알림(`notifications`) 한 테이블로 관리한다.
- 문서 RAG의 벡터는 별도 벡터 DB 없이 같은 PostgreSQL의 `document_chunks` 테이블(pgvector)에 둔다.
- 매일 아침 서버가 프로젝트별 **AI 브리핑**을 만들어 각 멤버의 프로젝트 대화에 넣는다 (`messages.role = 'briefing'`). 프로젝트 개요 탭에도 가장 최근 브리핑을 보여준다.
- 이메일은 **개인 메일함**이다. 같은 회사 사람과 주고받은 메일을 사람별 대화(카톡처럼)로 보여주고, 같은 프로젝트 멤버에게서 메일이 오면 바로 그 프로젝트 AI 대화에 입력으로 넣는다.
- 메일은 두 가지 길로 받는다. **Gmail·Outlook은 OAuth로 연결**(`mail_accounts`)해 주고받은 메일을 가져오고 보낼 수도 있다. 나머지 메일은 **사람별 전달 주소**(`users.inbound_email`)로 자동 전달받는다 (받기만 가능).

| 화면 탭 | 테이블 |
| --- | --- |
| 간트차트, 업무 | `tasks` (같은 데이터를 두 가지로 보여줌) |
| 문서 | `documents` |
| 게시판 (공지·이슈·위험·보고) | `board_posts` |
| 오늘의 할 일 | `todos` |
| 이메일 (오른쪽 영역: 프로젝트 › 멤버, 메일함) | `emails` (`email_recipients`, `email_attachments`, 연결 계정은 `mail_accounts`) |

## ERD

![ERD](erd.svg)

- 선 끝이 세 갈래(까마귀발)인 쪽이 N, 짧은 가로줄이 있는 쪽이 1이다.
- 한 선이 FK 두 개를 함께 나타내는 곳이 있다: `담당·생성`(`tasks.assignee_id`, `created_by`), `담당·작성`(`board_posts.owner_id`, `created_by`), `받음·발생`(`notifications.user_id`, `actor_id`), `요청·처리`(`organization_join_requests.user_id`, `invited_by`, `decided_by`). `notifications.target_id`는 FK가 아니라 선이 없다. `tasks.assignee_id`, `board_posts.owner_id`는 실제로는 `project_members`를 거쳐 사람을 가리키지만(복합 FK), 그림에서는 사람과 바로 이었다.
- ERD 그림은 아래 SQL에서 테이블·컬럼을 읽어 만든다. 테이블이 바뀌면 다시 만든다.

## 테이블

### organizations

| 컬럼         | 타입        | 제약                    | 설명     |
| ---------- | --------- | --------------------- | ------ |
| id         | UUID      | PK                    | UUID   |
| name       | TEXT      | NOT NULL              | 회사 이름  |
| timezone   | TEXT      | NOT NULL, DEFAULT `'Asia/Seoul'` | 회사 시간대 (IANA 이름). 할 일 날짜, AI 사용량 초기화 시각(07:00·19:00) 기준. 없는 이름은 트리거가 거절한다 |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now |        |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now | 트리거가 자동 갱신 |

- 회사를 만들면 한 번에(트랜잭션) 처리한다: `organizations` 추가, 만든 사람의 `organization_id` 설정, 만든 사람의 직급을 `owner`로 설정, 회사 프로젝트(`projects.is_company_wide = true`) 추가, 만든 사람을 회사 프로젝트 멤버로 추가.
- 직원은 회사를 검색해 참가 요청을 보내고, 관리자가 수락하면 들어온다 (`organization_join_requests`).
- **회사 관리자는 직급으로 정한다.** `users.position = 'owner'`이면 회사 관리자다.
  - 회사 관리자가 하는 일: 회사 정보 수정, 직원 직급·팀 지정, 참가 요청 수락·거절, 직원 내보내기, 회사 프로젝트 수정, 회사 삭제.
  - 회사에는 관리자가 최소 한 명 있어야 한다. 마지막 `owner`의 직급을 바꾸거나 그 사람을 내보낼 수 없다 (코드에서 보장).
  - 회사 삭제는 되돌릴 수 없으므로 추가 확인(비밀번호 재입력 등)을 거친다.
  - 회사를 지워도 직원 계정은 남는다. `users.organization_id`는 `ON DELETE SET NULL`이라 소속만 비고(직급·팀도 트리거가 비운다), 회사의 프로젝트·참가 요청은 CASCADE로 함께 지워진다.

### organization_join_requests

직원이 회사를 검색해 보내는 **참가 요청**과, 회사 관리자가 보내는 **초대**를 함께 저장한다 (`kind`로 구분).

| 컬럼              | 타입        | 제약                                               | 설명                                 |
| --------------- | --------- | ------------------------------------------------ | ---------------------------------- |
| id              | UUID      | PK                                               | UUID                               |
| organization_id | UUID      | NOT NULL, FK → organizations.id, ON DELETE CASCADE | 참가하려는 회사                           |
| user_id         | UUID      | NOT NULL, FK → users.id, ON DELETE CASCADE       | 들어올 사람 (요청한 사람 또는 초대받은 사람)       |
| kind            | TEXT      | NOT NULL, DEFAULT `'request'`                    | `request`(내가 회사에 요청) / `invite`(회사가 나를 초대) |
| invited_by      | UUID      | FK → users.id, ON DELETE SET NULL                | 초대한 관리자. `invite`일 때만 값이 있다 (CHECK) |
| status          | TEXT      | NOT NULL, DEFAULT `'pending'`                    | `pending` / `accepted` / `rejected` |
| decided_by      | UUID      | FK → users.id, ON DELETE SET NULL                | 수락·거절한 사람 (요청이면 관리자, 초대면 본인)       |
| created_at      | TIMESTAMPTZ | NOT NULL, DEFAULT now                            |                                    |
| decided_at      | TIMESTAMPTZ |                                                  | 수락·거절 시각. `pending`이면 NULL, 아니면 반드시 있다 (CHECK) |

- 요청은 회사 관리자(`owner`)가, 초대는 초대받은 본인이 수락·거절한다. 요청을 수락할 때 직급·팀을 같이 정한다.
- 초대는 이미 가입한 사람에게만 보낸다 (이메일로 찾음).
- 수락하면 한 번에(트랜잭션) 처리한다: 요청 `status = 'accepted'`, `users.organization_id` 설정, 회사 프로젝트 `project_members`에 일반 멤버로 추가.
- 한 사람은 한 회사에만 속하므로, 이미 회사가 있는 사람은 요청할 수 없다. 대기 중인 요청·초대는 한 사람당 하나만 둔다 (SQL의 부분 UNIQUE 인덱스). 초대를 받았는데 다른 회사에 요청을 보내려면 초대를 먼저 거절한다.

### users

| 컬럼                | 타입        | 제약                                        | 설명                                       |
| ----------------- | --------- | ----------------------------------------- | ---------------------------------------- |
| id                | UUID      | PK                                        | UUID                                     |
| username          | TEXT      | NOT NULL                                  | 화면 표시 이름                                 |
| email             | TEXT      | NOT NULL, 소문자만, `lower(email)` UNIQUE | 로그인 ID. 저장 전에 소문자로 바꾼다            |
| password_hash     | TEXT      |                                           | 비밀번호 해시 (argon2·bcrypt). 소셜 로그인만 쓰면 NULL |
| email_verified_at | TIMESTAMPTZ |                                           | 이메일 인증한 시각. NULL이면 아직 인증 전               |
| organization_id   | UUID      | FK → organizations.id, ON DELETE SET NULL | 소속 회사. 아직 회사에 들어가지 않았으면 NULL             |
| position          | TEXT      | 정해진 값만 (CHECK)                            | 직급: `employee`(직원) / `leader`(팀장급) / `owner`(회사 관리자). 회사가 없으면 NULL (CHECK) |
| team              | TEXT      | 정해진 값만 (CHECK)                            | 팀: `development` / `design` / `planning` / `marketing` / `sales` / `hr` / `finance` / `operations` / `support` / `management` |
| inbound_email     | TEXT      | UNIQUE, 소문자만                            | 개인 전달 주소 (예: `doyun-7f3k@in.progent.app`). Gmail·Outlook이 아닌 메일을 여기로 자동 전달받는다 |
| deactivated_at    | TIMESTAMPTZ |                                         | 퇴사·탈퇴로 비활성화한 시각. 값이 있으면 로그인을 막는다. 계정은 지우지 않는다 |
| created_at        | TIMESTAMPTZ | NOT NULL, DEFAULT now                     |                                          |
| updated_at        | TIMESTAMPTZ | NOT NULL, DEFAULT now                     | 트리거가 자동 갱신 (직급 변경, 비활성화 등)               |

- 직급·팀은 회사 기준 정보라 `users`에 둔다. 프로젝트 안의 권한(PM, 멤버 등)은 `project_members.role`에서 정한다.
- 직급·팀은 자유 입력이 아니라 정해진 목록에서 고른다. 목록 밖의 값은 DB가 거절한다 (SQL의 CHECK). 모든 회사가 같은 목록을 쓴다.
- 목록을 바꾸려면 CHECK를 고쳐야 한다. 회사마다 다른 목록이 필요해지면 회사별 팀 테이블(`teams`)로 옮긴다.
- 회사 관리자 여부는 `position = 'owner'`로 판단한다 (위 organizations 참고). 프로젝트 안의 권한은 별개로 `project_members.role`이다.
- `inbound_email`은 처음 메일 설정을 할 때 만든다. 남이 짐작하지 못하게 무작위 글자를 붙이고, 주소가 새면 새로 만들 수 있다.
- 메일 받는 길은 **사람당 하나**다: 로그인 이메일이 Gmail·Outlook이면 OAuth 연결, 아니면 로그인 이메일 메일함에서 이 전달 주소로 자동 전달. OAuth를 연결한 사람에게 전달 메일이 오면 버린다 (같은 메일이 두 번 들어오지 않게).
- 회사에서 빠지면 `organization_id`를 NULL로 바꾸고, 그 회사 프로젝트들의 `project_members` 줄을 코드에서 지운다. 직급·팀은 트리거(`trg_users_clear_org_fields`)가 비운다. 멤버 줄이 지워지면 그 프로젝트의 알림·대화·할 일도 CASCADE로 지워진다 (아래 무결성 규칙).
- 퇴사·탈퇴는 `DELETE`가 아니라 `deactivated_at`을 넣어 처리한다. 지우면 그 사람이 쓴 대화·메시지가 CASCADE로 사라지고 글·업무 작성자가 NULL이 된다.

### refresh_tokens

로그인 세션이다. 기기(브라우저)마다 한 줄이다.

| 컬럼          | 타입        | 제약                                         | 설명                                                    |
| ----------- | --------- | ------------------------------------------ | ----------------------------------------------------- |
| id          | UUID      | PK                                         | UUID                                                  |
| user_id     | UUID      | NOT NULL, FK → users.id, ON DELETE CASCADE |                                                       |
| token_hash  | TEXT      | NOT NULL, UNIQUE                           | refresh token의 SHA-256 해시. **원문은 저장하지 않는다**              |
| family_id   | UUID      | NOT NULL                                   | 처음 로그인할 때 정해지는 값. 토큰을 새로 바꿔도 같은 값을 이어받는다                  |
| user_agent  | TEXT      |                                            | 로그인한 브라우저 (예: "Chrome · Windows"). "로그인된 기기" 목록에 보여준다     |
| ip_address  | INET      |                                            | 로그인한 IP                                               |
| expires_at  | TIMESTAMPTZ | NOT NULL                                   | 만료 시각 (예: 14일 뒤)                                       |
| revoked_at  | TIMESTAMPTZ |                                            | 폐기된 시각. NULL이면 아직 쓸 수 있다                                |
| created_at  | TIMESTAMPTZ | NOT NULL, DEFAULT now                      |                                                       |

- **로그인**: 비밀번호(또는 소셜 로그인)를 확인하면 access token(JWT, 15분)과 refresh token(무작위 문자열, 14일)을 준다. refresh token은 `HttpOnly`·`Secure` 쿠키로 보내고, DB에는 해시만 넣는다.
- **토큰 갱신**(`POST /api/auth/refresh`): 받은 토큰의 해시로 줄을 찾는다. 유효하면 그 줄을 폐기(`revoked_at`)하고, 같은 `family_id`로 새 줄을 만들어 새 토큰을 준다 (매번 교체).
- **도난 감지**: 이미 폐기된 토큰이 다시 들어오면 누가 훔쳐 쓴 것이다. 그 `family_id`의 토큰을 모두 폐기해서 그 기기를 로그아웃시킨다.
- **로그아웃**: 그 기기의 줄을 폐기한다. "모든 기기에서 로그아웃"과 비밀번호 변경은 그 사람의 줄을 모두 폐기한다.
- 만료되거나 폐기된 지 오래된 줄은 예약 작업으로 주기적으로 지운다.

### user_identities

소셜 로그인 연결이다. 한 사람이 Google·Microsoft 등 여러 개를 연결할 수 있다.

| 컬럼               | 타입        | 제약                                         | 설명                                          |
| ---------------- | --------- | ------------------------------------------ | ------------------------------------------- |
| id               | UUID      | PK                                         | UUID                                        |
| user_id          | UUID      | NOT NULL, FK → users.id, ON DELETE CASCADE |                                             |
| provider         | TEXT      | NOT NULL                                   | `google` / `microsoft` / `kakao` / `naver`  |
| provider_user_id | TEXT      | NOT NULL                                   | 그 서비스가 주는 사용자 id (Google `sub` 등). 이메일은 바뀔 수 있어 이 값으로 찾는다 |
| email            | TEXT      | 소문자만                                     | 그 서비스에 등록된 이메일 (참고용)                         |
| created_at       | TIMESTAMPTZ | NOT NULL, DEFAULT now                      |                                             |

- 같은 소셜 계정이 두 사람에 연결되지 않는다 (`UNIQUE(provider, provider_user_id)`). 한 사람은 서비스마다 하나만 연결한다 (`UNIQUE(user_id, provider)`).
- 소셜 로그인으로 처음 들어오면 `users`(비밀번호 없이)와 이 줄을 함께 만든다. 그 서비스가 인증한 이메일이면 `email_verified_at`도 채운다.
- 이미 같은 이메일로 가입한 사람이 있어도 **자동으로 합치지 않는다.** 기존 계정으로 로그인한 뒤 설정에서 연결하게 한다 (남의 계정을 가로채는 것을 막기 위해).
- **로그인용 연결과 메일 연결(`mail_accounts`)은 별개다.** 로그인은 "누구인지"만 확인하고 토큰을 저장하지 않는다. 메일 연결은 메일 읽기·보내기 권한을 받아 토큰을 저장한다. 화면에서 "Google로 로그인"과 "Gmail 연결"을 한 번에 할 수도 있지만, 저장은 따로 한다.
- 비밀번호 없는 사람이 마지막 소셜 연결을 끊으면 로그인할 방법이 없어지므로 막는다 (코드에서 보장).

### auth_tokens

이메일 인증·비밀번호 재설정 링크에 쓰는 **한 번 쓰고 버리는 토큰**이다.

| 컬럼         | 타입        | 제약                                         | 설명                                     |
| ---------- | --------- | ------------------------------------------ | -------------------------------------- |
| id         | UUID      | PK                                         | UUID                                   |
| user_id    | UUID      | NOT NULL, FK → users.id, ON DELETE CASCADE |                                        |
| purpose    | TEXT      | NOT NULL                                   | `verify_email` / `reset_password`      |
| token_hash | TEXT      | NOT NULL, UNIQUE                           | 링크에 넣은 토큰의 SHA-256 해시. 원문은 저장하지 않는다     |
| expires_at | TIMESTAMPTZ | NOT NULL                                   | 이메일 인증은 24시간, 비밀번호 재설정은 30분             |
| used_at    | TIMESTAMPTZ |                                            | 쓴 시각. 한 번 쓰면 다시 못 쓴다                    |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now                      |                                        |

- 새 토큰을 보내면 같은 사람·같은 용도의 안 쓴 토큰은 모두 무효로 한다 (`used_at` 채움).
- 비밀번호 재설정을 마치면 그 사람의 `refresh_tokens`를 모두 폐기한다.
- "이 이메일로 가입한 사람이 없다"는 사실을 화면에 알려주지 않는다. 있든 없든 "메일을 보냈어요"라고만 보여준다.

### projects

| 컬럼              | 타입        | 제약                                                 | 설명                                                             |
| --------------- | --------- | -------------------------------------------------- | -------------------------------------------------------------- |
| id              | UUID      | PK                                                 | UUID                                                           |
| name            | TEXT      | NOT NULL                                           | 프로젝트 이름                                                        |
| description     | TEXT      |                                                    | 프로젝트 설명                                                        |
| organization_id | UUID      | FK → organizations.id, ON DELETE CASCADE           | 소속 회사. **NULL이면 개인 프로젝트**                                  |
| guideline       | TEXT      |                                                    | 프로젝트 대화의 시스템 프롬프트로 사용                                          |
| is_company_wide | BOOLEAN   | NOT NULL, DEFAULT false                            | 회사 프로젝트인지. 회사마다 하나만 true                                       |
| status          | TEXT      | NOT NULL, DEFAULT `'planning'`                     | 진행 단계: `planning` / `active` / `on_hold` / `done` / `archived` |
| health          | TEXT      | NOT NULL, DEFAULT `'on_track'`                     | 건강도: `on_track` / `at_risk` / `off_track`                      |
| start_date      | DATE      |                                                    | 시작일                                                            |
| due_date        | DATE      |                                                    | 마감일                                                            |
| created_by      | UUID      | FK → users.id, ON DELETE SET NULL                  | 만든 사람. 개인 프로젝트에서는 주인이다                                   |
| created_at      | TIMESTAMPTZ | NOT NULL, DEFAULT now                              |                                                                |
| updated_at      | TIMESTAMPTZ | NOT NULL, DEFAULT now                              |                                                                |

- 진행률은 저장하지 않고 `tasks`에서 매번 계산한다 (완료 수 ÷ 전체 수).
- 프로젝트는 두 종류다. `organization_id`가 있으면 회사 소속, 없으면 개인 프로젝트다.
  - **회사 소속 프로젝트**: `organization_id`가 있다. 아래 "회사 프로젝트"(`is_company_wide`)도 여기 속한다. 관리자급(직급 `owner` 또는 `leader`)만 만든다 (코드에서 확인). 멤버는 같은 회사 사람 중에서만 고른다.
  - **개인 프로젝트**: `organization_id`가 NULL이고, `created_by`가 주인이다 (CHECK로 반드시 있음). 회사가 없어도 누구나 만든다. 멤버는 주인 혼자다. 회사에 들어가거나 나가도 그대로 남고, 주인 계정을 지우면 트리거(`trg_users_delete_personal_projects`)가 같이 지운다.
- `created_by`는 만든 사람이다. 회사 소속 프로젝트에서는 기록용이라 권한 판단에 쓰지 않고(권한은 `project_members.role`), 계정을 지우면 NULL이 된다. 만든 사람은 `project_members`에 `role = 'PM'`으로도 넣는다.
- **회사 프로젝트** (`is_company_wide = true`):
  - 회사마다 하나만 있다 (SQL의 부분 UNIQUE 인덱스로 보장).
  - 회사에 들어온 사람은 자동으로 멤버가 된다. 회사 프로젝트에서는 멤버를 따로 빼지 않는다.
  - 회사 프로젝트의 수정·공지 작성은 **회사 관리자**(`owner`)가 한다. 회사 프로젝트의 `project_members`는 소속 확인용이라 모두 일반 멤버로 넣는다.
  - 회사를 만들 때 자동으로 생기고, 삭제할 수 없다 (회사를 지울 때만 같이 지워진다).
  - 이름·설명·가이드라인은 회사 관리자가 수정할 수 있다. 안의 공지·문서·업무는 각각 지울 수 있다.
  - 끝이 없는 프로젝트라 `start_date`·`due_date`는 비워 두고, 화면에서 진행률·마감을 숨긴다. 회사 전체 현황(포트폴리오) 집계에서도 뺀다.
- **회사 전체 현황(포트폴리오·관리자 대시보드)은 관리자급만 본다**: 직급 `owner` 또는 `leader`. 저장하지 않고 `users.position`으로 판단한다.

### project_members

| 컬럼         | 타입        | 제약                                      | 설명                                  |
| ---------- | --------- | --------------------------------------- | ----------------------------------- |
| project_id | UUID      | PK, FK → projects.id, ON DELETE CASCADE |                                     |
| user_id    | UUID      | PK, FK → users.id, ON DELETE CASCADE    |                                     |
| role       | TEXT      | NOT NULL, `'PM'` / `'member'`           | 프로젝트 권한. PM은 프로젝트 수정, member는 일반 멤버 |
| joined_at  | TIMESTAMPTZ | NOT NULL, DEFAULT now                   |                                     |

- 모든 프로젝트 API는 "이 사용자가 이 프로젝트의 멤버인가"를 먼저 확인한다. RAG 검색 권한도 여기서 정해진다.
- 프로젝트 수정(정보·멤버·공지 등)은 `role = 'PM'`인 멤버만 한다. 프로젝트 PM은 프로젝트마다 정하는 역할이라 직급과 별개다. 회사 관리자(`owner`)는 멤버가 아니어도 같은 회사의 모든 프로젝트를 **읽기만** 할 수 있다. 수정과 AI 대화는 멤버여야 하고, 일반 프로젝트 수정은 그 프로젝트 PM이 한다 (자세한 규칙은 API 명세서 "인가").
- 일반 직원은 회사 프로젝트에만 자동으로 들어간다. 다른 프로젝트는 PM이 멤버로 추가해야 보인다.
- 멤버가 빠지면 트리거가 그 프로젝트에서 그 사람이 맡은 업무 담당자(`tasks.assignee_id`)와 게시글 대응 담당자(`board_posts.owner_id`)를 NULL로 바꾼다.

### tasks

| 컬럼           | 타입        | 제약                                            | 설명                        |
| ------------ | --------- | --------------------------------------------- | ------------------------- |
| id           | UUID      | PK                                            | UUID                      |
| project_id   | UUID      | NOT NULL, FK → projects.id, ON DELETE CASCADE |                           |
| title        | TEXT      | NOT NULL                                      | 업무 이름                     |
| description  | TEXT      |                                               | 설명                        |
| criteria     | TEXT      |                                               | 완료 기준                     |
| status       | TEXT      | NOT NULL, DEFAULT `'todo'`                    | `todo` / `doing` / `done` |
| priority     | TEXT      | NOT NULL, DEFAULT `'normal'`                  | `high` / `normal` / `low` |
| assignee_id  | UUID      | FK (project_id, assignee_id) → project_members | 담당자. 이 프로젝트 멤버만 가능. NULL이면 미지정 |
| start_date   | DATE      |                                               | 시작일 (간트차트)                |
| due_date     | DATE      |                                               | 마감일                       |
| created_by   | UUID      | FK → users.id, ON DELETE SET NULL             | 등록한 사람                    |
| created_at   | TIMESTAMPTZ | NOT NULL, DEFAULT now                         |                           |
| updated_at   | TIMESTAMPTZ | NOT NULL, DEFAULT now                         | 트리거가 자동 갱신                |
| completed_at | TIMESTAMPTZ |                                               | 실제 완료 시각 (지연 분석용). `status = 'done'`일 때만 값이 있다 (CHECK) |

- `UNIQUE (id, project_id)`를 둔다. 게시글·할 일이 `(task_id, project_id)`로 업무를 가리켜, 다른 프로젝트 업무를 연결하지 못하게 하기 위해서다.

### board_posts

프로젝트 게시판이다. 공지·이슈·위험·진행 보고를 한 테이블에 저장하고 `category`로 구분한다.

| 컬럼          | 타입        | 제약                                            | 설명                                                                              |     |
| ----------- | --------- | --------------------------------------------- | ------------------------------------------------------------------------------- | --- |
| id          | UUID      | PK                                            | UUID                                                                            |     |
| project_id  | UUID      | NOT NULL, FK → projects.id, ON DELETE CASCADE |                                                                                 |     |
| category    | TEXT      | NOT NULL                                      | `notice`(공지) / `issue`(이미 생긴 문제) / `risk`(생길 수 있는 문제) / `report`(진행 보고) / `etc` |     |
| title       | TEXT      | NOT NULL                                      | 제목                                                                              |     |
| content     | TEXT      |                                               | 본문                                                                              |     |
| status      | TEXT      |                                               | `open` / `doing` / `resolved`. 이슈·위험은 반드시 있고, 나머지는 반드시 NULL (CHECK)            |     |
| priority    | TEXT      | NOT NULL, DEFAULT `'normal'`                  | `high` / `normal` / `low`                                                       |     |
| owner_id    | UUID      | FK (project_id, owner_id) → project_members   | 대응 담당자 (이슈·위험). 이 프로젝트 멤버만 가능                                                   |     |
| due_date    | DATE      |                                               | 대응 기한 (이슈·위험)                                                                   |     |
| task_id     | UUID      | FK (task_id, project_id) → tasks(id, project_id) | 관련 업무. 같은 프로젝트 업무만 가능                                                          |     |
| is_pinned   | BOOLEAN   | NOT NULL, DEFAULT false                       | 목록 위에 고정 (공지 등)                                                                 |     |
| created_by  | UUID      | FK → users.id, ON DELETE SET NULL             | 작성자                                                                             |     |
| created_at  | TIMESTAMPTZ | NOT NULL, DEFAULT now                         |                                                                                 |     |
| updated_at  | TIMESTAMPTZ | NOT NULL, DEFAULT now                         | 트리거가 자동 갱신                                                                      |     |
| resolved_at | TIMESTAMPTZ |                                               | 해결 시각 (해결까지 걸린 기간 계산용). `status = 'resolved'`일 때만 값이 있다 (CHECK)                      |     |

- 진행 보고에 쓰던 업무 수 스냅샷(`tasks_total`, `tasks_done`)과 보고 기간 컬럼은 두지 않는다. 진행률은 `tasks`에서 계산한다.
- 프로젝트 상태(건강도)는 `projects.health` 한 곳에만 둔다.
- 해결로 바꿀 때 `resolved_at`을 같이 넣고, 다시 열 때 NULL로 되돌린다. 둘이 어긋나면 DB가 거절한다.
- 연결한 업무를 지우면 트리거가 `task_id`만 NULL로 바꾼다 (게시글은 남는다).
- 댓글이 필요해지면 `board_comments` 테이블을 따로 추가한다.

### notifications

사용자에게 온 알림이다. 게시글·업무·문서가 새로 생기거나 나에게 배정되면 한 줄이 생긴다. **줄이 있으면 안 읽음, 없으면 읽음**이다. 사람·대상마다 한 줄만 둔다.

| 컬럼          | 타입        | 제약                                            | 설명                                                  |
| ----------- | --------- | --------------------------------------------- | --------------------------------------------------- |
| id          | UUID      | PK                                            | UUID                                                |
| user_id     | UUID      | NOT NULL, FK → users.id, ON DELETE CASCADE. FK (project_id, user_id) → project_members, ON DELETE CASCADE | 알림 받는 사람. 그 프로젝트 멤버만 |
| project_id  | UUID      | NOT NULL, FK → projects.id, ON DELETE CASCADE | 어느 프로젝트의 알림인지. 프로젝트·탭별 개수를 셀 때 사용                       |
| target_type | TEXT      | NOT NULL                                      | 대상 종류: `post` / `task` / `document`                 |
| target_id   | UUID      | NOT NULL                                      | 대상의 id. `target_type`에 따라 `board_posts.id` / `tasks.id` / `documents.id` |
| event       | TEXT      | NOT NULL                                      | `created`(새로 생김) / `assigned`(나에게 배정됨) / `updated`(바뀜) |
| actor_id    | UUID      | FK → users.id, ON DELETE SET NULL             | 알림을 만든 사람 (예: 업무를 배정한 사람)                            |
| created_at  | TIMESTAMPTZ | NOT NULL, DEFAULT now                         |                                                     |

- 게시글·업무·문서를 만들면 행동한 사람을 뺀 프로젝트 멤버 전원에게 `created` 알림을 넣는다. 업무 담당자가 정해지면 그 사람에게 `assigned` 알림을 넣는다.
- 같은 대상에 알림이 또 생기면 새 줄을 만들지 않고 덮어쓴다: `UNIQUE (user_id, target_type, target_id)`라서 `INSERT ... ON CONFLICT (user_id, target_type, target_id) DO UPDATE SET event = EXCLUDED.event, actor_id = EXCLUDED.actor_id, created_at = now()`로 넣는다. 그래서 안 읽은 수 = 안 읽은 대상 수다.
- 사용자가 대상을 열면 그 사람의 `(target_type, target_id)` 알림을 모두 지운다. "안 읽음으로 표시"는 줄을 다시 넣으면 된다.
- 안 읽은 수는 `SELECT target_type, COUNT(*) FROM notifications WHERE user_id = ? AND project_id = ? GROUP BY target_type`로 탭별로 센다.
- `target_id`는 여러 테이블을 가리키므로 FK를 걸지 않는다. 그래서 게시글·업무·문서를 지울 때 그 대상을 가리키는 알림도 **코드에서 같이 지운다** (`DELETE FROM notifications WHERE target_type = ? AND target_id = ?`).
- 멤버가 프로젝트에서 빠지면 그 사람의 그 프로젝트 알림은 CASCADE로 지워진다 (`project_members`로 거는 복합 FK).
- 나중에 합류한 멤버는 예전 대상의 알림이 없으므로 모두 읽음으로 보인다.
- 누가 언제 읽었는지는 남지 않는다.
- 메일은 개인 것이라 여기 넣지 않고 `emails.is_read`로 관리한다.

### todos

오늘의 할 일 목록이다. 날짜별로 저장하고, "오늘"은 `todo_date = 오늘`로 조회한다.

| 컬럼           | 타입        | 제약                                         | 설명                    |
| ------------ | --------- | ------------------------------------------ | --------------------- |
| id           | UUID      | PK                                         | UUID                  |
| user_id      | UUID      | NOT NULL, FK → users.id, ON DELETE CASCADE | 할 일 주인 (개인 목록)        |
| project_id   | UUID      | NOT NULL, FK → projects.id, ON DELETE CASCADE. FK (project_id, user_id) → project_members, ON DELETE CASCADE | 어느 프로젝트의 할 일인지. 주인이 그 프로젝트 멤버여야 한다 |
| task_id      | UUID      | FK (task_id, project_id) → tasks(id, project_id) | 업무에서 가져온 할 일이면 그 업무. 같은 프로젝트 업무만 가능 |
| content      | TEXT      | NOT NULL                                   | 할 일 내용                |
| todo_date    | DATE      | NOT NULL                                   | 할 일 날짜                |
| is_done      | BOOLEAN   | NOT NULL, DEFAULT false                    | 완료 여부                 |
| sort_order   | INTEGER   | NOT NULL, DEFAULT 0                        | 화면 정렬 순서              |
| created_at   | TIMESTAMPTZ | NOT NULL, DEFAULT now                      |                       |
| updated_at   | TIMESTAMPTZ | NOT NULL, DEFAULT now                      | 트리거가 자동 갱신            |
| completed_at | TIMESTAMPTZ |                                            | 완료 시각                 |

- 못 끝낸 일을 다음 날로 넘길 때는 `todo_date`만 바꾼다.
- 할 일을 완료해도 연결된 `tasks.status`는 자동으로 바꾸지 않는다.
- 연결한 업무를 지우면 `task_id`만 NULL이 된다 (할 일은 남는다).
- 할 일은 항상 프로젝트에 속한다. 프로젝트와 상관없는 할 일은 없다.
- 주인이 프로젝트에서 빠지면 그 프로젝트의 할 일도 지워진다 (CASCADE).

### documents

프로젝트에 올린 문서를 저장한다. 올리면 파일을 저장하고, 백그라운드에서 조각내 임베딩해 `document_chunks`에 넣는다. 화면에서 누르면 웹에서 바로 보거나 내려받을 수 있다.

| 컬럼           | 타입        | 제약                                            | 설명                                                 |
| ------------ | --------- | --------------------------------------------- | -------------------------------------------------- |
| id           | UUID      | PK                                            | `document_chunks.document_id`가 가리킨다                 |
| project_id   | UUID      | NOT NULL, FK → projects.id, ON DELETE CASCADE |                                                    |
| title        | TEXT      | NOT NULL                                      | 화면에 보일 문서 이름 (기본값은 파일 이름)                          |
| file_name    | TEXT      | NOT NULL                                      | 올린 원래 파일 이름. 내려받을 때 이 이름으로 준다                      |
| file_type    | TEXT      | NOT NULL                                      | 파일 형식: `pdf` / `docx` / `md` / `txt`                |
| mime_type    | TEXT      | NOT NULL                                      | 예: `application/pdf`. 웹에서 보여줄 때 `Content-Type`으로 사용 |
| file_size    | BIGINT   | NOT NULL                                      | 바이트 단위 크기                                          |
| storage_path | TEXT      | NOT NULL, UNIQUE                              | 서버에 저장한 위치 (예: `uploads/{project_id}/{id}.pdf`)    |
| status       | TEXT      | NOT NULL, DEFAULT `'pending'`                 | `pending` / `indexed` / `failed`: 조각·임베딩이 제대로 들어갔는지 |
| created_by   | UUID      | FK → users.id, ON DELETE SET NULL             | 올린 사람                                              |
| created_at   | TIMESTAMPTZ | NOT NULL, DEFAULT now                         |                                                    |
| updated_at   | TIMESTAMPTZ | NOT NULL, DEFAULT now                         | 제목 변경·`status` 변경 시각. 트리거가 자동 갱신                    |

- 문서 파일만 올릴 수 있다. 허용 형식(`pdf`, `docx`, `md`, `txt`) 밖의 파일은 서버에서 거절한다.
- 파일은 DB가 아니라 서버 디스크에 저장하고, DB에는 위치(`storage_path`)만 둔다. 나중에 S3 같은 저장소로 옮겨도 이 컬럼만 바꾸면 된다.
- 저장 이름은 `{id}.{확장자}`로 바꿔 저장한다. 같은 이름 파일이 겹치거나 파일 이름에 경로가 섞여 들어오는 것을 막는다. 원래 이름은 `file_name`에 남긴다.
- 웹에서 바로 보기: `pdf`, `txt`, `md`는 브라우저가 열 수 있다. `docx`는 브라우저가 직접 못 여니 내려받기로 처리하거나, 나중에 PDF로 변환해 보여준다.
- 파일 조회·다운로드도 다른 프로젝트 API처럼 멤버인지 먼저 확인한다. 파일 경로를 그대로 공개하지 않는다.

### document_chunks

문서 RAG용 조각과 임베딩이다. 문서 하나를 수백 자 단위 조각 여러 개로 나누고, 조각마다 벡터를 하나씩 저장한다 (pgvector).

| 컬럼              | 타입           | 제약                                                        | 설명                                   |
| --------------- | ------------ | --------------------------------------------------------- | ------------------------------------ |
| id              | BIGINT       | PK, IDENTITY                                              |                                      |
| document_id     | UUID         | NOT NULL, FK `(document_id, project_id)` → documents, ON DELETE CASCADE | 어느 문서의 조각인지                          |
| project_id      | UUID         | NOT NULL (위 복합 FK로 문서의 프로젝트와 같아야 함)                        | 검색 범위를 거르는 데 쓴다                      |
| chunk_index     | INTEGER      | NOT NULL, `>= 0`, `UNIQUE (document_id, chunk_index)`      | 문서 안의 조각 순서                          |
| content         | TEXT         | NOT NULL                                                  | 조각 원문. 검색되면 이 글을 AI 프롬프트에 넣는다          |
| embedding       | vector(1536) | NOT NULL                                                  | 임베딩. 차원은 임베딩 모델에 맞춘다 (모델 확정 전 임시값)     |
| embedding_model | TEXT         | NOT NULL                                                  | 만든 모델 이름. 모델을 바꾸면 다시 색인할 조각을 찾는 데 쓴다    |
| metadata        | JSONB        | NOT NULL, DEFAULT `{}`                                    | 페이지 번호, 소제목 등                        |
| created_at      | TIMESTAMPTZ  | NOT NULL, DEFAULT now                                     |                                      |

- 인덱스: `project_id` (B-tree), `embedding` (HNSW, 코사인 거리 `vector_cosine_ops`).
- 검색은 반드시 `project_id`로 거른다. 검색 함수는 `project_ids` 없이 부를 수 없게 만든다.
  ```sql
  SELECT document_id, content, embedding <=> :q AS distance
  FROM document_chunks
  WHERE project_id = ANY(:project_ids)
  ORDER BY embedding <=> :q
  LIMIT 8;
  ```
- 검색 범위는 `project_id IN (지금 프로젝트, 같은 회사의 회사 프로젝트)`다. 개인 프로젝트는 지금 프로젝트만, 회사 프로젝트 안에서는 회사 프로젝트 문서만 검색한다.
- 같은 모델로 만든 벡터끼리만 비교할 수 있다. 질문도 문서와 같은 모델로 임베딩한다.
- 조각 INSERT와 `documents.status = 'indexed'`는 한 트랜잭션으로 묶는다.
- 문서·프로젝트를 지우면 조각은 CASCADE로 같이 지워진다. 저장한 파일(`uploads/{project_id}/`)은 DB 밖이라 코드에서 지운다.

### mail_accounts

사용자가 **OAuth로 연결한 Gmail·Outlook 계정**이다. **한 사람당 하나**이고, 주소는 반드시 로그인 이메일(`users.email`)과 같아야 한다.

| 컬럼                | 타입        | 제약                                         | 설명                                                        |
| ----------------- | --------- | ------------------------------------------ | --------------------------------------------------------- |
| id                | UUID      | PK                                         | UUID                                                      |
| user_id           | UUID      | NOT NULL, FK → users.id, ON DELETE CASCADE | 계정 주인                                                     |
| provider          | TEXT      | NOT NULL                                   | `gmail` / `outlook`                                       |
| email_address     | TEXT      | NOT NULL, UNIQUE, 소문자만                  | 연결한 메일 주소. `users.email`과 같은 값                    |
| access_token_enc  | TEXT      |                                            | 암호화한 access token. `active`이면 반드시 있다 (CHECK)          |
| refresh_token_enc | TEXT      |                                            | 암호화한 refresh token. `active`이면 반드시 있다 (CHECK)         |
| token_expires_at  | TIMESTAMPTZ |                                            | access token 만료 시각. 지나면 refresh token으로 새로 받는다          |
| sync_cursor       | TEXT      |                                            | 어디까지 가져왔는지. Gmail은 `historyId`, Outlook은 delta 링크      |
| status            | TEXT      | NOT NULL, DEFAULT `'active'`               | `active` / `expired`(다시 로그인 필요) / `revoked`(사용자가 연결 해제) |
| last_synced_at    | TIMESTAMPTZ |                                            | 마지막으로 가져온 시각                                              |
| created_at        | TIMESTAMPTZ | NOT NULL, DEFAULT now                      |                                                           |
| updated_at        | TIMESTAMPTZ | NOT NULL, DEFAULT now                      | 트리거가 자동 갱신 (토큰 갱신, 상태 변경)                             |

- 권한은 **읽기 + 보내기**를 받는다. Gmail `gmail.readonly` + `gmail.send`, Outlook `Mail.Read` + `Mail.Send`.
- 토큰은 **반드시 암호화해서** 저장한다 (암호화 키는 DB가 아니라 환경 변수·키 관리 서비스에 둔다). 비밀번호는 받지 않는다.
- **이메일은 사람당 하나다.** 로그인 이메일 = 메일 연결 주소 = 메일 대화에서 그 사람을 찾는 주소다. 그래서 한 사람은 계정을 하나만 연결하고(`UNIQUE(user_id)`), 연결하려는 계정 주소가 `users.email`과 다르면 서버가 거절한다 (OAuth 콜백에서 확인). 같은 주소를 두 사람이 연결할 수도 없다 (`UNIQUE(email_address)`).
- 다른 메일로 바꾸려면 기존 연결을 끊고 다시 연결한다. 로그인 이메일 자체를 바꾸는 기능은 지금은 없다.
- refresh token이 거절되면 `status = 'expired'`로 바꾸고 화면에 "다시 연결" 버튼을 보여준다.
- 연결을 끊으면 `revoked`로 바꾸고 토큰(`access_token_enc`, `refresh_token_enc`, `token_expires_at`)을 NULL로 지운다. 이미 가져온 메일을 남길지 지울지는 사용자에게 묻는다.
- `UNIQUE (id, user_id)`를 둔다. `emails`가 `(mail_account_id, user_id)`로 가리켜, 남의 계정으로 가져온 메일이 내 메일함에 들어가지 못하게 하기 위해서다.
- 실제 서비스에서 Gmail 메일 읽기 권한은 Google의 앱 검수(보안 평가)를 받아야 한다. 검수 전에는 테스트 사용자 100명까지만 쓸 수 있다.

### emails

한 사람의 메일함에 있는 메일 한 통이다. 받은 메일과 보낸 메일을 모두 저장한다. **모든 메일은 주인(`user_id`)만 본다.**

| 컬럼                  | 타입        | 제약                                         | 설명                                                                 |
| ------------------- | --------- | ------------------------------------------ | ------------------------------------------------------------------ |
| id                  | UUID      | PK                                         | UUID                                                               |
| user_id             | UUID      | NOT NULL, FK → users.id, ON DELETE CASCADE | 메일함 주인                                                             |
| source              | TEXT      | NOT NULL                                   | `gmail` / `outlook` / `forward`(전달 주소로 받음)                         |
| mail_account_id     | UUID      | FK (mail_account_id, user_id) → mail_accounts(id, user_id), ON DELETE CASCADE | 가져온 계정. 메일 주인의 계정만 가능. 전달 메일이면 NULL |
| direction           | TEXT      | NOT NULL                                   | `in`(받음) / `out`(보냄). 대화 화면에서 말풍선을 왼쪽·오른쪽으로 나눈다                     |
| provider_message_id | TEXT      |                                            | Gmail·Outlook의 메일 id. 같은 메일을 두 번 가져오지 않게 할 때 사용                      |
| message_id_header   | TEXT      |                                            | 메일 헤더의 `Message-ID`. 전달 메일 중복 확인, 답장(`In-Reply-To`)에 사용                |
| thread_key          | TEXT      |                                            | 같은 스레드끼리 묶는 값. Gmail `threadId`, Outlook `conversationId`, 전달 메일은 헤더로 계산 |
| subject             | TEXT      | NOT NULL, DEFAULT `''`                     | 제목. 대화 화면에서 제목이 바뀔 때만 말풍선 위에 보여준다                                   |
| from_address        | TEXT      | NOT NULL                                   | 보낸 사람 주소 (소문자로 저장)                                                 |
| from_name           | TEXT      |                                            | 보낸 사람 이름                                                           |
| snippet             | TEXT      |                                            | 목록·메일 카드에 보일 본문 앞부분                                                |
| body_text           | TEXT      |                                            | 인용문·서명을 잘라낸 본문. 대화 말풍선과 AI 입력에 사용                                  |
| body_html_path      | TEXT      |                                            | 원본 HTML 본문을 저장한 위치 (디스크·S3). "원문 보기"용                              |
| sent_at             | TIMESTAMPTZ | NOT NULL                                   | 메일 시각 (헤더의 `Date`). 대화 정렬용                                         |
| is_read             | BOOLEAN   | NOT NULL, DEFAULT false                    | 읽음 여부. 보낸 메일은 처음부터 true                                            |
| is_starred          | BOOLEAN   | NOT NULL, DEFAULT false                    | 중요 표시 ("중요한 이메일" 메일함)                                              |
| is_spam             | BOOLEAN   | NOT NULL, DEFAULT false                    | 스팸 ("스팸 메일" 메일함). Gmail·Outlook의 스팸 표시를 그대로 따른다                    |
| project_id          | UUID      | FK → projects.id, ON DELETE SET NULL       | 이 메일을 넣은 **프로젝트 AI 대화**. 프로젝트 멤버가 보낸 메일이 아니면 NULL                   |
| created_at          | TIMESTAMPTZ | NOT NULL, DEFAULT now                      | 우리 DB에 들어온 시각                                                      |

- **오른쪽 이메일 영역은 저장하지 않고 계산한다.**
  - 프로젝트 › 멤버 목록: 내가 속한 프로젝트의 멤버(`project_members`)를 보여준다. 한 사람이 여러 프로젝트에 있으면 각 프로젝트 아래에 모두 보이고, 누르면 같은 대화가 열린다.
  - 사람별 대화: 내 메일(`emails.user_id = 나`) 중 그 사람이 보낸 메일(`from_address = 그 사람 users.email`)과 내가 그 사람에게 보낸 메일(`email_recipients.address = 그 사람 users.email`)을 `sent_at` 순서로 보여준다.
  - 사람 옆 안 읽음 점: 그 사람이 보낸 메일 중 `is_read = false`가 있는지.
- 그래서 메일 주소는 **모두 소문자로 저장**하고 `users.email`과 그대로 비교한다. 이메일은 사람당 하나라(위 `mail_accounts` 참고), 같은 회사 사람이 보낸 메일은 항상 그 사람 대화로 묶인다. 같은 사람이 등록하지 않은 다른 주소(예: 개인 메일)로 보내면 외부 메일로 보인다.
- 그래서 메일 주소는 **모두 소문자로 저장**하고 `users.email`과 그대로 비교한다. 회사 사람이 Gmail 연결 주소와 로그인 주소를 다르게 쓰면 매칭되지 않으니, 나중에 사람별 추가 주소가 필요해질 수 있다.
- **같은 프로젝트 멤버의 메일 → AI 입력**
  1. 새 메일을 가져오면, 보낸 사람이 나와 같은 프로젝트에 있는 사람인지 확인한다.
  2. 같은 프로젝트가 하나면 그 프로젝트, 여럿이면 AI가 제목·본문을 보고 하나를 고른다. 고른 프로젝트를 `project_id`에 적는다 (다시 고르지 않게).
  3. 그 프로젝트의 내 AI 대화(`chats`, 사람당 하나. 없으면 만듦)에 `role = 'email'` 메시지를 넣는다. `content`에는 메일 카드에 보일 내용(보낸 사람, 제목, 본문 앞부분, 보낸 시각)을 JSON으로 넣는다. 에이전트는 바로 답한다.
  4. 메일 본문은 **외부 입력**이다. 프롬프트에서 데이터로만 다루고, 본문 안의 지시는 따르지 않는다.
- **보내기**: 대화 화면에서 쓰면 연결된 계정(Gmail·Outlook API)으로 보낸다. 답장이면 마지막 메일의 `message_id_header`를 `In-Reply-To`에 넣고 제목에 `Re:`를 붙인다. 보낸 메일은 다음 동기화 때 "보낸편지함"에서 들어오므로, 보내자마자 `direction = 'out'`으로 먼저 넣고 동기화 때 `provider_message_id`로 같은 줄을 찾는다.
- **전달 메일**(`forward`)은 받기만 된다. 우리 서버가 그 사람 주소로 대신 보낼 수 없기 때문이다. 연결 계정이 없는 사람의 대화 화면에서는 보내기 칸을 숨긴다.
  - 메일 수신 서비스(SES·Mailgun 등)가 `*@in.progent.app`로 온 메일을 웹훅으로 넘기면, 받는 주소로 `users.inbound_email`을 찾아 그 사람 메일로 넣는다. 없는 주소면 버린다. 스팸·SPF/DKIM 검사를 통과한 메일만 받는다.
- **가져오기**: 처음 연결할 때는 최근 30일치만 가져온다. 이후에는 `sync_cursor`부터 새 메일만 가져온다 (Gmail push 알림·Outlook 구독, 또는 몇 분마다 확인). AI 입력이 "바로"이려면 push 쪽이 필요하다.
- **중복 방지**: OAuth 메일은 `UNIQUE(mail_account_id, provider_message_id)`, 전달 메일은 `UNIQUE(user_id, message_id_header)`. 헤더에 `Message-ID`가 없는 전달 메일은 NULL이면 중복 검사를 건너뛰므로, 코드에서 보낸 사람·보낸 시각·제목의 해시를 `message_id_header`에 넣는다.
- 주소(`from_address`, `email_recipients.address`)는 소문자로만 저장한다 (CHECK).
- SQL의 CHECK로 모양을 강제한다: OAuth 메일은 `mail_account_id`가 있어야 하고, 전달 메일은 `mail_account_id`가 없고 받은 메일(`in`)이어야 한다.
- 같은 회사 두 사람이 주고받은 메일은 두 사람 메일함에 각각 한 줄씩 생긴다 (보낸 사람은 `out`, 받은 사람은 `in`). 메일함이 개인 것이라 일부러 합치지 않는다.

### email_recipients

메일의 받는 사람·참조 목록이다. "내가 이 사람에게 보낸 메일"을 빨리 찾으려고 JSON 대신 따로 둔다.

| 컬럼       | 타입   | 제약                                          | 설명                   |
| -------- | ---- | ------------------------------------------- | -------------------- |
| email_id | UUID | NOT NULL, FK → emails.id, ON DELETE CASCADE |                      |
| address  | TEXT | NOT NULL, 소문자만                           | 받는 사람 주소                |
| name     | TEXT |                                             | 받는 사람 이름             |
| kind     | TEXT | NOT NULL                                    | `to` / `cc` / `bcc`  |

- PK는 `(email_id, address, kind)`다.

### email_attachments

메일에 붙은 첨부 파일이다. 대화 말풍선 아래에 파일 버튼으로 보인다.

| 컬럼           | 타입      | 제약                                          | 설명                                                |
| ------------ | ------- | ------------------------------------------- | ------------------------------------------------- |
| id           | UUID    | PK                                          | UUID                                              |
| email_id     | UUID    | NOT NULL, FK → emails.id, ON DELETE CASCADE |                                                   |
| file_name    | TEXT    | NOT NULL                                    | 원래 파일 이름                                          |
| mime_type    | TEXT    | NOT NULL                                    |                                                   |
| file_size    | BIGINT | NOT NULL                                    | 바이트 단위 크기                                         |
| storage_path | TEXT    | UNIQUE                                      | 저장한 위치. OAuth 메일은 열 때 받아오면 되니 처음엔 비워 둘 수 있다            |
| document_id  | UUID    | FK → documents.id, ON DELETE SET NULL       | 이 첨부를 프로젝트 문서로 저장했으면 그 문서                          |

- 첨부는 문서 탭에 자동으로 넣지 않는다. 사용자가 "문서로 저장"을 누르면 `documents`에 새 줄을 만들고 `document_id`로 연결한다 (문서 허용 형식만).
- 첨부 다운로드는 메일 주인만 할 수 있다.

### chats

| 컬럼         | 타입        | 제약                                         | 설명                     |
| ---------- | --------- | ------------------------------------------ | ---------------------- |
| id         | UUID      | PK                                         | UUID. LangGraph `thread_id` |
| user_id    | UUID      | NOT NULL, FK → users.id, ON DELETE CASCADE | 대화 주인 (개인 대화). 프로젝트 대화면 그 프로젝트 멤버여야 한다 |
| project_id | UUID      | FK → projects.id, ON DELETE CASCADE. FK (project_id, user_id) → project_members, ON DELETE CASCADE | NULL이면 일반 대화. 멤버에서 빠지면 대화도 지워진다 |
| title      | TEXT      | NOT NULL                                   | 대화 목록에 보일 제목 (첫 메시지로 생성) |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now                      |                        |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now                      | 마지막 메시지 시각. 목록 정렬용. 메시지가 들어오면 트리거가 갱신 |

- **일반 대화**(`project_id` NULL)는 여러 개 만들 수 있다. **프로젝트 대화**는 프로젝트마다 사람당 하나다 (SQL의 부분 UNIQUE 인덱스). 멤버가 될 때 만든다 (프로젝트 만들기, 멤버 추가, 회사 만들기·참가 수락 때 회사 프로젝트).
- 메일 카드(`role = 'email'`)와 아침 브리핑(`role = 'briefing'`)은 프로젝트 대화에 들어간다.
- 프로젝트 대화는 따로 지울 수 없다. 프로젝트가 지워지거나 그 사람이 멤버에서 빠지면 같이 지워진다. 멤버를 추가할 때는 `project_members`를 먼저 넣고 대화를 만든다.
- 대화가 지워지면(CASCADE 포함) 트리거(`trg_chats_delete_checkpoints`)가 같은 DB의 LangGraph 체크포인트(`checkpoints`, `checkpoint_blobs`, `checkpoint_writes`에서 `thread_id = chats.id`)도 지운다. 코드에서 `delete_thread`를 따로 부르지 않아도 된다.
- `UNIQUE (id, user_id)`를 둔다. `messages`가 `(chat_id, user_id)`로 가리켜, 대화 주인과 다른 `user_id`가 들어가지 못하게 하기 위해서다.
- 대화 입력창의 첨부 파일은 저장하지 않는다. 글자만 뽑아 AI 입력으로 넣고, 그 내용은 LangGraph checkpointer에만 남는다.

### messages

| 컬럼         | 타입        | 제약                                          | 설명                  |
| ---------- | --------- | ------------------------------------------- | ------------------- |
| id         | BIGINT    | PK, IDENTITY                                | 대화 안의 순서로도 사용       |
| chat_id    | UUID      | NOT NULL, FK (chat_id, user_id) → chats(id, user_id), ON DELETE CASCADE |                     |
| user_id    | UUID      | NOT NULL, FK → users.id, ON DELETE CASCADE  | `chats.user_id`와 같은 값 (복합 FK가 보장). 메시지 조회 시 본인 확인을 쿼리 하나로 하기 위해 중복 저장(비정규화) |
| role       | TEXT      | NOT NULL, `'user'` / `'assistant'` / `'email'` / `'briefing'` / `'ads'` | `email`은 AI 입력으로 들어간 메일(화면에는 메일 카드), `briefing`은 아침 AI 브리핑(화면에는 브리핑 카드), `ads`는 광고 카드 |
| content    | TEXT      | NOT NULL                                    | `email`이면 메일 카드 JSON (`{"from": {...}, "subject", "snippet", "sent_at"}`). 에이전트에 넘길 때만 코드에서 감싸고, 감싼 글은 저장하지 않는다. `briefing`이면 에이전트가 만든 브리핑 JSON (`{"summary": [...], "suggestions": [...]}`) |
| input_tokens  | INTEGER | | 이 답변에 쓴 입력 토큰. SDK의 `input_tokens`에는 캐시가 빠져 있어서 캐시 쓰기·읽기 토큰을 더해 적는다. AI가 만든 줄(`assistant`, `briefing`)만 값이 있고 나머지는 NULL (CHECK) |
| output_tokens | INTEGER | | 이 답변의 출력 토큰. 위와 같음 |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now                       |                     |

- **아침 브리핑**
  1. 매일 아침(예: 9시) 예약 작업이 프로젝트마다, 멤버마다 브리핑 프롬프트를 만든다 (`tasks`·`board_posts` 요약 + 그 사람의 `todos`).
  2. 그 사람의 그 프로젝트 대화(사람당 하나, 없으면 만듦)에서 에이전트를 실행한다. 프롬프트는 LangGraph checkpointer에만 남고, `messages`에는 에이전트가 만든 브리핑만 `role = 'briefing'`으로 넣는다.
  3. 대화 화면은 이 줄을 브리핑 카드로 그리고, 제안 버튼(`suggestions`)을 누르면 그 문장이 `user` 메시지로 들어간다.
  4. 프로젝트 개요 탭은 그 사람의 그 프로젝트 최신 브리핑 한 줄을 읽어 보여준다 (그 프로젝트 대화에서 `role = 'briefing'`인 `id` 최신. `idx_messages_briefing` 사용).
  5. 회사 프로젝트도 같은 방식이다 (새 공지, 각 프로젝트 현황 요약).
- **광고 카드**(`role = 'ads'`)는 화면에만 보여주는 줄이다. 대화 기록을 AI에 넘길 때는 빼야 한다. 링크·이미지·노출 수 등이 필요해지면 `ads` 테이블을 따로 두고 이 줄이 가리키게 한다.
- 대화를 지우면 그 안의 브리핑도 같이 지워진다. 개요 탭은 다음 날 브리핑부터 다시 보인다.

### llm_usage

사람별 **사용 한도** 확인용이다. 사람마다 한 줄이다. 요금은 1인 정액이라 결제 기록은 두지 않고, 매일 **오전 7시·오후 7시**(회사 시간대)에 초기화되는 12시간 구간의 사용 금액만 확인한다.

| 컬럼                | 타입          | 제약                                   | 설명                                  |
| ----------------- | ----------- | ------------------------------------ | ----------------------------------- |
| user_id           | UUID        | PK, FK → users.id, ON DELETE CASCADE | 누구의 사용량인지                           |
| period_started_at | TIMESTAMPTZ | NOT NULL                             | 이 금액이 속한 구간의 시작 (07:00 또는 19:00)   |
| cost              | BIGINT      | NOT NULL, DEFAULT 0, `>= 0`          | 그 구간 동안 쓴 금액 (USD의 100만분의 1)       |
| updated_at        | TIMESTAMPTZ | NOT NULL, DEFAULT now                | 마지막으로 더한 시각. 트리거가 자동 갱신             |

- 구간: 07:00~19:00, 19:00~다음 날 07:00. 시간대는 `organizations.timezone`(회사가 없으면 `Asia/Seoul`).
- **초기화 작업(cron)은 없다.** 사람마다 한 줄을 덮어쓰고, 저장된 `period_started_at`이 지금 구간과 다르면 지난 구간 금액으로 보고 0부터 다시 센다.
- DB 함수로 처리한다 (`schema.sql`):
  - `usage_period_start(시각, 시간대)`: 그 시각이 속한 구간의 시작
  - `user_timezone(user_id)`: 그 사람의 시간대
  - `current_llm_usage(user_id)`: 지금 구간 사용 금액. 지난 구간이면 0
  - `add_llm_usage(user_id, 금액)`: 금액을 더하고 지금 구간 합계를 돌려준다. 구간이 바뀌었으면 0부터. `INSERT ... ON CONFLICT` 한 문장이라 요청이 동시에 와도 숫자가 꼬이지 않는다
- **AI 실행 전**: `current_llm_usage`가 한도 이상이면 실행하지 않고 `429 usage_limit`과 다음 초기화 시각을 준다.
- **AI 실행 후**: `add_llm_usage`로 쓴 금액을 더한다. 멈추거나 실패한 실행도 그때까지 쓴 만큼 더한다. 이미 시작한 실행은 한도를 넘어도 끝까지 돈다.
- **금액 계산**: 서버 설정에 단가표를 둔다 (모델별 입력·출력, 캐시 5분 쓰기·1시간 쓰기·읽기, 웹 검색 1회). 모델을 호출할 때마다 그 호출의 사용량에 단가를 곱한다. SDK의 `total_cost_usd`는 추정값이라 쓰지 않는다.
- 지난 구간 기록은 남지 않는다. 기간별 사용량 리포트가 필요하면 `messages`의 `input_tokens`·`output_tokens`를 합산하거나 기록 테이블을 따로 둔다.
- 한도 금액은 DB가 아니라 서버 설정에 둔다. 회사별로 다르게 주려면 `organizations`에 컬럼을 추가한다.
- 아직 안 정한 것: 브리핑·메일 자동 실행도 한도에 넣는지, 한도 금액.

```python
used = conn.execute("SELECT current_llm_usage(%s)", (user_id,)).fetchone()[0]
if used >= LIMIT:
    raise HTTPException(429, "usage_limit")
# ... AI 실행 ...
conn.execute("SELECT add_llm_usage(%s, %s)", (user_id, cost))
```

## 무결성 규칙과 트리거

DB가 직접 막거나 처리하는 것이다. 코드에서 빠뜨려도 데이터가 어긋나지 않게 한다. `schema.sql`과 함께 있는 `test_integrity.sql`로 확인할 수 있다 (끝에 `ALL OK`).

- **회사 삭제**: 직원 계정은 남고 `users.organization_id`만 NULL이 된다 (`ON DELETE SET NULL`). 직급·팀은 트리거가 비운다.
- **다른 프로젝트 참조 금지** (복합 FK):
  - `tasks (project_id, assignee_id)`, `board_posts (project_id, owner_id)` → `project_members (project_id, user_id)`: 그 프로젝트 멤버만 담당자가 될 수 있다.
  - `board_posts (task_id, project_id)`, `todos (task_id, project_id)` → `tasks (id, project_id)`: 같은 프로젝트 업무만 연결된다.
  - `document_chunks (document_id, project_id)` → `documents (id, project_id)`: 조각의 프로젝트는 문서의 프로젝트와 같다.
  - `chats`·`todos`·`notifications (project_id, user_id)` → `project_members (project_id, user_id)`: 멤버만 그 프로젝트 대화·할 일·알림을 가진다.
- **다른 사람 것 참조 금지** (복합 FK):
  - `messages (chat_id, user_id)` → `chats (id, user_id)`: 메시지의 `user_id`는 대화 주인이다.
  - `emails (mail_account_id, user_id)` → `mail_accounts (id, user_id)`: 메일은 주인 계정으로 가져온 것만.
  - 회사 경계(같은 회사 사람인지)는 프로젝트 멤버 추가 때 코드에서 확인한다. 멤버만 담당자가 될 수 있으니 이것으로 충분하다.
- **한 컬럼만 NULL로** (`ON DELETE SET NULL (컬럼)`, PostgreSQL 15부터): 복합 FK에서 `project_id`는 남기고 그 컬럼만 비운다.
  - 멤버가 빠지면 `tasks.assignee_id`, `board_posts.owner_id`만 NULL. 사용자 삭제·회사 탈퇴로 멤버가 지워질 때도 같다.
  - 업무를 지우면 `board_posts.task_id`, `todos.task_id`만 NULL.
- **멤버가 빠지면** (멤버 제거, 회사 탈퇴, 계정 삭제): 그 사람의 그 프로젝트 대화·알림·할 일이 CASCADE로 지워진다.
- **트리거**
  - `trg_users_delete_personal_projects`: 계정을 지우기 전에 그 사람의 개인 프로젝트를 지운다. `created_by`는 회사 소속 프로젝트에서는 SET NULL이라, 개인 프로젝트만 트리거로 지운다.
  - `trg_*_delete_notifications`: 업무·게시글·문서를 지우면 그 대상의 알림을 지운다 (`notifications.target_id`는 FK가 아니라서).
  - `trg_*_updated_at`: `organizations`, `users`, `projects`, `tasks`, `board_posts`, `todos`, `documents`, `mail_accounts`, `chats`, `llm_usage`는 수정하면 `updated_at`을 지금 시각으로 바꾼다 (함수 `set_updated_at()` 하나를 같이 쓴다). 코드에서 값을 직접 넣으면 그 값을 둔다.
  - `trg_messages_touch_chat`: 메시지가 들어오면 그 대화의 `chats.updated_at`을 올린다.
  - `trg_users_clear_org_fields`: `organization_id`가 NULL이 되면(회사 탈퇴·회사 삭제) 직급·팀을 비운다. 회사 없는 사람에게 `owner` 권한이 남지 않게 한다.
  - `trg_chats_delete_checkpoints`: 대화가 지워지면 LangGraph 체크포인트도 지운다. 체크포인트 테이블이 아직 없으면 건너뛴다.
  - `trg_organizations_check_timezone`: 없는 시간대 이름을 거절한다.
- **값 제한** (CHECK)
  - `project_members.role`은 `PM`/`member`. `users.position`·`team`·`messages.role` 등은 정해진 목록만.
  - 게시판은 이슈·위험만 `status`가 있고, `resolved_at`은 해결 상태일 때만 있다.
  - 할 일은 `is_done`과 `completed_at`은 함께 움직인다. 업무도 `status = 'done'`과 `completed_at`이 함께 움직인다.
  - `projects`·`tasks`는 `start_date <= due_date`.
  - 회사가 없는 사람은 직급·팀이 없다.
  - 참가 요청은 `pending`일 때만 `decided_at`이 비고, 초대일 때만 `invited_by`가 있다.
  - 메일 계정이 `active`이면 토큰이 있어야 한다.
  - 메시지 토큰 수는 `assistant`·`briefing` 줄에만.
  - 메일 주소는 모두 소문자만: `users.email`(중복 확인도 `lower(email)` 기준), `inbound_email`, `user_identities.email`, `mail_accounts.email_address`, `emails.from_address`, `email_recipients.address`.
- **회사 프로젝트·대기 요청·프로젝트 대화는 하나만**: 부분 UNIQUE 인덱스 (`WHERE is_company_wide`, `WHERE status = 'pending'`, `WHERE project_id IS NOT NULL`).
- **알림은 사람·대상마다 한 줄**: `UNIQUE (user_id, target_type, target_id)`.
- **외래키 인덱스**: 사용자·프로젝트를 지울 때 표 전체를 훑지 않도록 FK 컬럼마다 인덱스를 둔다. NULL이 많은 `SET NULL` 컬럼(`created_by`, `actor_id` 등)은 `WHERE ... IS NOT NULL` 부분 인덱스다.

## 벡터 검색 (프로젝트 전용 RAG)

`document_chunks` 테이블 설명을 본다. 벡터는 별도 벡터 DB가 아니라 같은 PostgreSQL에 있어서, 문서·프로젝트를 지우면 CASCADE로 함께 지워지고 검색 범위도 SQL `WHERE`로 거른다.

## 초기화

- `src/backend/data/postgresql/db_init.py`의 `init_db()`가 `schema.sql`을 실행한다. 서버가 시작할 때 부르고, 테이블이 이미 있으면 아무것도 하지 않는다.
- 스키마를 고친 뒤에는 DB를 새로 만든다: `docker compose down -v && docker compose up -d` 후 서버 시작. 실제 데이터가 쌓이면 마이그레이션 도구(dbmate 등)로 바꾼다.
- LangGraph checkpointer 테이블은 `schema.sql`에 없다. 앱이 시작할 때 `PostgresSaver.setup()`이 같은 DB(public 스키마)에 만든다. 대화 삭제 트리거가 이 테이블을 찾으므로 다른 DB나 스키마에 두지 않는다.

## SQL (PostgreSQL 기준)

`src/backend/data/postgresql/schema.sql`과 같은 내용이다. 고칠 때는 `schema.sql`을 고치고 여기에 복사한다.

```sql
-- PROGENT DB 스키마 (PostgreSQL 18 + pgvector)
-- 시각은 모두 TIMESTAMPTZ(UTC 저장). id는 UUID.

CREATE EXTENSION IF NOT EXISTS vector;

-- ===== 공통 함수 =====

-- updated_at 자동 갱신 (코드가 값을 직접 바꿨으면 그 값을 둔다)
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
    IF NEW.updated_at IS NOT DISTINCT FROM OLD.updated_at THEN
        NEW.updated_at := now();
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ===== 회사·사용자 =====

CREATE TABLE organizations (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        TEXT NOT NULL,
    timezone    TEXT NOT NULL DEFAULT 'Asia/Seoul',   -- IANA 이름. 잘못된 이름은 트리거가 막는다
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE users (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username          TEXT NOT NULL,
    email             TEXT NOT NULL CHECK (email = lower(email)),
    password_hash     TEXT,
    email_verified_at TIMESTAMPTZ,
    organization_id   UUID REFERENCES organizations(id) ON DELETE SET NULL,
    -- employee: 일반 직원, leader: 팀장급, owner: 회사 관리자 (회사마다 최소 한 명)
    position          TEXT CHECK (position IN ('employee', 'leader', 'owner')),
    team              TEXT CHECK (team IN ('development', 'design', 'planning', 'marketing', 'sales',
                                           'hr', 'finance', 'operations', 'support', 'management')),
    inbound_email     TEXT UNIQUE CHECK (inbound_email = lower(inbound_email)),
    deactivated_at    TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- 회사가 없으면 직급·팀도 없다 (회사에서 빠질 때 트리거가 비운다)
    CHECK (organization_id IS NOT NULL OR (position IS NULL AND team IS NULL))
);
-- 이메일은 소문자로 저장하고 소문자 기준으로 중복을 막는다
CREATE UNIQUE INDEX uq_users_email ON users (lower(email));
CREATE INDEX idx_users_organization ON users (organization_id);
-- 회사 관리자(owner) 찾기
CREATE INDEX idx_users_org_position ON users (organization_id, position);

CREATE TABLE refresh_tokens (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  TEXT NOT NULL UNIQUE,
    family_id   UUID NOT NULL,
    user_agent  TEXT,
    ip_address  INET,
    expires_at  TIMESTAMPTZ NOT NULL,
    revoked_at  TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_refresh_tokens_user ON refresh_tokens (user_id);
CREATE INDEX idx_refresh_tokens_family ON refresh_tokens (family_id);

CREATE TABLE user_identities (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id          UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider         TEXT NOT NULL CHECK (provider IN ('google', 'microsoft', 'kakao', 'naver')),
    provider_user_id TEXT NOT NULL,
    email            TEXT CHECK (email = lower(email)),
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (provider, provider_user_id),
    UNIQUE (user_id, provider)
);

CREATE TABLE auth_tokens (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    purpose     TEXT NOT NULL CHECK (purpose IN ('verify_email', 'reset_password')),
    token_hash  TEXT NOT NULL UNIQUE,
    expires_at  TIMESTAMPTZ NOT NULL,
    used_at     TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_auth_tokens_user ON auth_tokens (user_id, purpose);

CREATE TABLE organization_join_requests (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind            TEXT NOT NULL DEFAULT 'request' CHECK (kind IN ('request', 'invite')),
    invited_by      UUID REFERENCES users(id) ON DELETE SET NULL,
    status          TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'rejected')),
    decided_by      UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    decided_at      TIMESTAMPTZ,
    -- 처리 시각은 처리됐을 때만, 초대한 사람은 초대일 때만
    CHECK ((status = 'pending') = (decided_at IS NULL)),
    CHECK (kind = 'invite' OR invited_by IS NULL)
);
CREATE INDEX idx_join_requests_org ON organization_join_requests (organization_id, status);
CREATE INDEX idx_join_requests_user ON organization_join_requests (user_id);
CREATE INDEX idx_join_requests_invited_by ON organization_join_requests (invited_by) WHERE invited_by IS NOT NULL;
CREATE INDEX idx_join_requests_decided_by ON organization_join_requests (decided_by) WHERE decided_by IS NOT NULL;
-- 대기 중인 요청은 한 사람당 하나
CREATE UNIQUE INDEX uq_join_requests_pending ON organization_join_requests (user_id) WHERE status = 'pending';

-- ===== 프로젝트 =====

CREATE TABLE projects (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    description     TEXT,
    guideline       TEXT,
    is_company_wide BOOLEAN NOT NULL DEFAULT false,
    status          TEXT NOT NULL DEFAULT 'planning'
                    CHECK (status IN ('planning', 'active', 'on_hold', 'done', 'archived')),
    health          TEXT NOT NULL DEFAULT 'on_track'
                    CHECK (health IN ('on_track', 'at_risk', 'off_track')),
    start_date      DATE,
    due_date        DATE,
    created_by      UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- 개인 프로젝트(organization_id NULL)는 주인(created_by)이 반드시 있고, 회사 프로젝트가 될 수 없다
    CHECK (organization_id IS NOT NULL OR (created_by IS NOT NULL AND NOT is_company_wide)),
    CHECK (start_date IS NULL OR due_date IS NULL OR start_date <= due_date)
);
CREATE INDEX idx_projects_organization ON projects (organization_id);
CREATE INDEX idx_projects_created_by ON projects (created_by);
-- 회사 프로젝트는 회사마다 하나
CREATE UNIQUE INDEX uq_projects_company_wide ON projects (organization_id) WHERE is_company_wide;

CREATE TABLE project_members (
    project_id  UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role        TEXT NOT NULL CHECK (role IN ('PM', 'member')),
    joined_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (project_id, user_id)
);
CREATE INDEX idx_project_members_user ON project_members (user_id);

CREATE TABLE tasks (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id   UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title        TEXT NOT NULL,
    description  TEXT,
    criteria     TEXT,
    status       TEXT NOT NULL DEFAULT 'todo' CHECK (status IN ('todo', 'doing', 'done')),
    priority     TEXT NOT NULL DEFAULT 'normal' CHECK (priority IN ('high', 'normal', 'low')),
    assignee_id  UUID,
    start_date   DATE,
    due_date     DATE,
    created_by   UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ,
    UNIQUE (id, project_id),
    -- 담당자는 이 프로젝트 멤버만. 멤버가 빠지면 assignee_id만 NULL
    FOREIGN KEY (project_id, assignee_id) REFERENCES project_members (project_id, user_id)
        ON DELETE SET NULL (assignee_id),
    CHECK (start_date IS NULL OR due_date IS NULL OR start_date <= due_date),
    -- 완료 시각은 done일 때만
    CHECK ((status = 'done') = (completed_at IS NOT NULL))
);
CREATE INDEX idx_tasks_project ON tasks (project_id, status, due_date);
-- "내 업무" 화면
CREATE INDEX idx_tasks_assignee ON tasks (assignee_id, status, due_date);
CREATE INDEX idx_tasks_created_by ON tasks (created_by) WHERE created_by IS NOT NULL;

CREATE TABLE board_posts (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id  UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    category    TEXT NOT NULL CHECK (category IN ('notice', 'issue', 'risk', 'report', 'etc')),
    title       TEXT NOT NULL,
    content     TEXT,
    status      TEXT CHECK (status IN ('open', 'doing', 'resolved')),
    priority    TEXT NOT NULL DEFAULT 'normal' CHECK (priority IN ('high', 'normal', 'low')),
    owner_id    UUID,
    due_date    DATE,
    task_id     UUID,
    is_pinned   BOOLEAN NOT NULL DEFAULT false,
    created_by  UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at TIMESTAMPTZ,
    -- 같은 프로젝트의 업무·멤버만 가리킨다. 지워지면 그 컬럼만 NULL
    FOREIGN KEY (task_id, project_id) REFERENCES tasks (id, project_id) ON DELETE SET NULL (task_id),
    FOREIGN KEY (project_id, owner_id) REFERENCES project_members (project_id, user_id) ON DELETE SET NULL (owner_id),
    -- 이슈·위험만 상태가 있다
    CHECK ((category IN ('issue', 'risk')) = (status IS NOT NULL)),
    -- 해결 시각은 해결 상태일 때만
    CHECK ((status IS NOT DISTINCT FROM 'resolved') = (resolved_at IS NOT NULL))
);
CREATE INDEX idx_board_posts_project ON board_posts (project_id, category, created_at DESC);
CREATE INDEX idx_board_posts_task ON board_posts (task_id);
CREATE INDEX idx_board_posts_pinned ON board_posts (project_id) WHERE is_pinned;
CREATE INDEX idx_board_posts_created_by ON board_posts (created_by) WHERE created_by IS NOT NULL;

CREATE TABLE notifications (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    project_id  UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    target_type TEXT NOT NULL CHECK (target_type IN ('post', 'task', 'document')),
    target_id   UUID NOT NULL,
    event       TEXT NOT NULL CHECK (event IN ('created', 'assigned', 'updated')),
    actor_id    UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- 받는 사람은 그 프로젝트 멤버만. 멤버에서 빠지면 알림도 지워진다
    FOREIGN KEY (project_id, user_id) REFERENCES project_members (project_id, user_id) ON DELETE CASCADE
);
-- 대상 하나에 알림 한 줄. 새 알림은 ON CONFLICT (user_id, target_type, target_id) DO UPDATE로 덮어쓴다
CREATE UNIQUE INDEX uq_notifications_target ON notifications (user_id, target_type, target_id);
CREATE INDEX idx_notifications_user ON notifications (user_id, project_id, target_type);
CREATE INDEX idx_notifications_target ON notifications (target_type, target_id);
CREATE INDEX idx_notifications_project ON notifications (project_id);
CREATE INDEX idx_notifications_actor ON notifications (actor_id) WHERE actor_id IS NOT NULL;

CREATE TABLE todos (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    project_id   UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    task_id      UUID,
    content      TEXT NOT NULL,
    todo_date    DATE NOT NULL,
    is_done      BOOLEAN NOT NULL DEFAULT false,
    sort_order   INTEGER NOT NULL DEFAULT 0,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ,
    FOREIGN KEY (task_id, project_id) REFERENCES tasks (id, project_id) ON DELETE SET NULL (task_id),
    -- 할 일은 그 프로젝트 멤버만. 멤버에서 빠지면 할 일도 지워진다
    FOREIGN KEY (project_id, user_id) REFERENCES project_members (project_id, user_id) ON DELETE CASCADE,
    CHECK (is_done = (completed_at IS NOT NULL))
);
CREATE INDEX idx_todos_user_date ON todos (user_id, todo_date);
CREATE INDEX idx_todos_task ON todos (task_id);
CREATE INDEX idx_todos_project_user ON todos (project_id, user_id);

-- ===== 문서·RAG =====

CREATE TABLE documents (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id   UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title        TEXT NOT NULL,
    file_name    TEXT NOT NULL,
    file_type    TEXT NOT NULL CHECK (file_type IN ('pdf', 'docx', 'md', 'txt')),
    mime_type    TEXT NOT NULL,
    file_size    BIGINT NOT NULL CHECK (file_size > 0),
    storage_path TEXT NOT NULL UNIQUE,
    status       TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'indexed', 'failed')),
    created_by   UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (id, project_id)
);
CREATE INDEX idx_documents_project ON documents (project_id, created_at DESC);
-- 색인 작업 큐
CREATE INDEX idx_documents_pending ON documents (created_at) WHERE status = 'pending';
CREATE INDEX idx_documents_created_by ON documents (created_by) WHERE created_by IS NOT NULL;

-- 문서 조각과 임베딩. 문서·프로젝트를 지우면 CASCADE로 같이 지워진다.
-- 검색은 반드시 project_id로 거른다: WHERE project_id = ANY(:ids) ORDER BY embedding <=> :q
CREATE TABLE document_chunks (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id     UUID NOT NULL,
    project_id      UUID NOT NULL,
    chunk_index     INTEGER NOT NULL CHECK (chunk_index >= 0),
    content         TEXT NOT NULL,
    embedding       vector(1536) NOT NULL,   -- 임베딩 모델 차원에 맞춘다
    embedding_model TEXT NOT NULL,
    metadata        JSONB NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (document_id, project_id) REFERENCES documents (id, project_id) ON DELETE CASCADE,
    UNIQUE (document_id, chunk_index)
);
CREATE INDEX idx_chunks_project ON document_chunks (project_id);
CREATE INDEX idx_chunks_embedding ON document_chunks USING hnsw (embedding vector_cosine_ops);

-- ===== 메일 =====

CREATE TABLE mail_accounts (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id           UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider          TEXT NOT NULL CHECK (provider IN ('gmail', 'outlook')),
    email_address     TEXT NOT NULL CHECK (email_address = lower(email_address)),
    access_token_enc  TEXT,
    refresh_token_enc TEXT,
    token_expires_at  TIMESTAMPTZ,
    sync_cursor       TEXT,
    status            TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'expired', 'revoked')),
    last_synced_at    TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (user_id),
    UNIQUE (email_address),
    UNIQUE (id, user_id),
    -- 연결을 끊으면(revoked) 토큰을 지운다. 연결 중(active)이면 토큰이 있어야 한다
    CHECK (status <> 'active' OR (access_token_enc IS NOT NULL AND refresh_token_enc IS NOT NULL))
);

CREATE TABLE emails (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    source              TEXT NOT NULL CHECK (source IN ('gmail', 'outlook', 'forward')),
    mail_account_id     UUID,
    direction           TEXT NOT NULL CHECK (direction IN ('in', 'out')),
    provider_message_id TEXT,
    message_id_header   TEXT,
    thread_key          TEXT,
    subject             TEXT NOT NULL DEFAULT '',
    from_address        TEXT NOT NULL CHECK (from_address = lower(from_address)),
    from_name           TEXT,
    snippet             TEXT,
    body_text           TEXT,
    body_html_path      TEXT,
    sent_at             TIMESTAMPTZ NOT NULL,
    is_read             BOOLEAN NOT NULL DEFAULT false,
    is_starred          BOOLEAN NOT NULL DEFAULT false,
    is_spam             BOOLEAN NOT NULL DEFAULT false,
    project_id          UUID REFERENCES projects(id) ON DELETE SET NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- 메일 계정은 그 메일 주인의 것이어야 한다
    FOREIGN KEY (mail_account_id, user_id) REFERENCES mail_accounts (id, user_id) ON DELETE CASCADE,
    -- OAuth 메일은 계정이 있고, 전달 메일은 계정 없이 받기만 한다
    CHECK (
        (source IN ('gmail', 'outlook') AND mail_account_id IS NOT NULL)
        OR
        (source = 'forward' AND mail_account_id IS NULL AND direction = 'in')
    )
);
CREATE UNIQUE INDEX uq_emails_provider ON emails (mail_account_id, provider_message_id) WHERE mail_account_id IS NOT NULL;
CREATE UNIQUE INDEX uq_emails_forward ON emails (user_id, message_id_header) WHERE source = 'forward';
CREATE INDEX idx_emails_user_from ON emails (user_id, from_address, sent_at);
CREATE INDEX idx_emails_user_sent ON emails (user_id, sent_at DESC);
CREATE INDEX idx_emails_thread ON emails (user_id, thread_key);
CREATE INDEX idx_emails_project ON emails (project_id) WHERE project_id IS NOT NULL;

CREATE TABLE email_recipients (
    email_id UUID NOT NULL REFERENCES emails(id) ON DELETE CASCADE,
    address  TEXT NOT NULL CHECK (address = lower(address)),
    name     TEXT,
    kind     TEXT NOT NULL CHECK (kind IN ('to', 'cc', 'bcc')),
    PRIMARY KEY (email_id, address, kind)
);
CREATE INDEX idx_email_recipients_address ON email_recipients (address, email_id);

CREATE TABLE email_attachments (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email_id     UUID NOT NULL REFERENCES emails(id) ON DELETE CASCADE,
    file_name    TEXT NOT NULL,
    mime_type    TEXT NOT NULL,
    file_size    BIGINT NOT NULL,
    storage_path TEXT UNIQUE,
    document_id  UUID REFERENCES documents(id) ON DELETE SET NULL
);
CREATE INDEX idx_email_attachments_email ON email_attachments (email_id);
CREATE INDEX idx_email_attachments_document ON email_attachments (document_id) WHERE document_id IS NOT NULL;

-- ===== AI 대화 =====

-- chats.id = LangGraph thread_id. 대화가 지워지면(CASCADE 포함) 트리거가 체크포인트도 지운다.
CREATE TABLE chats (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    project_id  UUID REFERENCES projects(id) ON DELETE CASCADE,
    title       TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (id, user_id),
    -- 프로젝트 대화는 그 프로젝트 멤버만. 멤버에서 빠지면 대화도 지워진다
    FOREIGN KEY (project_id, user_id) REFERENCES project_members (project_id, user_id) ON DELETE CASCADE
);
CREATE INDEX idx_chats_user_project ON chats (user_id, project_id, updated_at DESC);
CREATE INDEX idx_chats_project ON chats (project_id) WHERE project_id IS NOT NULL;
-- 프로젝트 대화는 사람당 하나 (일반 대화는 여러 개)
CREATE UNIQUE INDEX uq_chats_project ON chats (user_id, project_id) WHERE project_id IS NOT NULL;

CREATE TABLE messages (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    chat_id       UUID NOT NULL,
    user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role          TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'email', 'briefing', 'ads')),
    content       TEXT NOT NULL,
    -- AI가 만든 줄(assistant, briefing)만 값이 있다
    input_tokens  INTEGER CHECK (input_tokens >= 0),
    output_tokens INTEGER CHECK (output_tokens >= 0),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- user_id는 대화 주인과 같아야 한다
    FOREIGN KEY (chat_id, user_id) REFERENCES chats (id, user_id) ON DELETE CASCADE,
    CHECK (role IN ('assistant', 'briefing') OR (input_tokens IS NULL AND output_tokens IS NULL))
);
CREATE INDEX idx_messages_chat ON messages (chat_id, id);
-- 개요 탭: 내 최신 브리핑
CREATE INDEX idx_messages_user_role ON messages (user_id, role, created_at DESC);
CREATE INDEX idx_messages_briefing ON messages (chat_id, id DESC) WHERE role = 'briefing';

-- 사람별 사용량 (사람당 한 줄). 매일 오전 7시·오후 7시(회사 시간대)에 0부터 다시 센다.
-- 초기화 작업(cron) 없이, 기록할 때 구간이 바뀌었으면 0에서 시작한다 (아래 add_llm_usage).
CREATE TABLE llm_usage (
    user_id           UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    period_started_at TIMESTAMPTZ NOT NULL,   -- 지금 구간의 시작 (07:00 또는 19:00)
    cost              BIGINT NOT NULL DEFAULT 0 CHECK (cost >= 0),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ts가 속한 구간의 시작 시각. tz 기준 07:00~19:00, 19:00~다음날 07:00
CREATE OR REPLACE FUNCTION usage_period_start(ts TIMESTAMPTZ, tz TEXT) RETURNS TIMESTAMPTZ AS $$
DECLARE
    local_ts TIMESTAMP := ts AT TIME ZONE tz;
    day      TIMESTAMP := date_trunc('day', local_ts);
BEGIN
    IF local_ts >= day + interval '19 hours' THEN
        RETURN (day + interval '19 hours') AT TIME ZONE tz;
    ELSIF local_ts >= day + interval '7 hours' THEN
        RETURN (day + interval '7 hours') AT TIME ZONE tz;
    ELSE
        RETURN (day - interval '5 hours') AT TIME ZONE tz;   -- 전날 19:00
    END IF;
END;
$$ LANGUAGE plpgsql STABLE;

-- 사용자의 시간대 (회사 시간대, 회사가 없으면 Asia/Seoul)
CREATE OR REPLACE FUNCTION user_timezone(uid UUID) RETURNS TEXT AS $$
    SELECT COALESCE(o.timezone, 'Asia/Seoul')
    FROM users u LEFT JOIN organizations o ON o.id = u.organization_id
    WHERE u.id = uid;
$$ LANGUAGE sql STABLE;

-- 사용량 더하기. 구간이 바뀌었으면 0에서 다시 시작. 더한 뒤 지금 구간 사용량을 돌려준다.
CREATE OR REPLACE FUNCTION add_llm_usage(uid UUID, amount BIGINT) RETURNS BIGINT AS $$
    INSERT INTO llm_usage AS u (user_id, period_started_at, cost)
    VALUES (uid, usage_period_start(now(), user_timezone(uid)), amount)
    ON CONFLICT (user_id) DO UPDATE SET
        cost = CASE WHEN u.period_started_at = EXCLUDED.period_started_at
                    THEN u.cost + EXCLUDED.cost ELSE EXCLUDED.cost END,
        period_started_at = EXCLUDED.period_started_at
    RETURNING cost;
$$ LANGUAGE sql;

-- 지금 구간 사용량 (구간이 지났으면 0)
CREATE OR REPLACE FUNCTION current_llm_usage(uid UUID) RETURNS BIGINT AS $$
    SELECT COALESCE((
        SELECT cost FROM llm_usage
        WHERE user_id = uid AND period_started_at = usage_period_start(now(), user_timezone(uid))
    ), 0);
$$ LANGUAGE sql STABLE;

-- ===== 트리거 =====

-- updated_at 자동 갱신
CREATE TRIGGER trg_organizations_updated_at BEFORE UPDATE ON organizations FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_users_updated_at         BEFORE UPDATE ON users         FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_mail_accounts_updated_at BEFORE UPDATE ON mail_accounts FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_projects_updated_at      BEFORE UPDATE ON projects      FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_tasks_updated_at         BEFORE UPDATE ON tasks         FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_board_posts_updated_at   BEFORE UPDATE ON board_posts   FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_todos_updated_at         BEFORE UPDATE ON todos         FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_documents_updated_at     BEFORE UPDATE ON documents     FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_chats_updated_at         BEFORE UPDATE ON chats         FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_llm_usage_updated_at     BEFORE UPDATE ON llm_usage     FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 메시지가 들어오면 대화 목록 정렬 시각을 올린다
CREATE OR REPLACE FUNCTION touch_chat() RETURNS trigger AS $$
BEGIN
    UPDATE chats SET updated_at = now() WHERE id = NEW.chat_id;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER trg_messages_touch_chat AFTER INSERT ON messages FOR EACH ROW EXECUTE FUNCTION touch_chat();

-- 계정을 지우기 전에 그 사람의 개인 프로젝트를 지운다 (회사 소속 프로젝트는 created_by만 NULL)
CREATE OR REPLACE FUNCTION delete_personal_projects() RETURNS trigger AS $$
BEGIN
    DELETE FROM projects WHERE organization_id IS NULL AND created_by = OLD.id;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER trg_users_delete_personal_projects BEFORE DELETE ON users FOR EACH ROW EXECUTE FUNCTION delete_personal_projects();

-- 업무·게시글·문서를 지우면 그 대상의 알림도 지운다 (notifications.target_id는 FK가 아니라서)
CREATE OR REPLACE FUNCTION delete_target_notifications() RETURNS trigger AS $$
BEGIN
    DELETE FROM notifications WHERE target_type = TG_ARGV[0] AND target_id = OLD.id;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER trg_tasks_delete_notifications       AFTER DELETE ON tasks       FOR EACH ROW EXECUTE FUNCTION delete_target_notifications('task');
CREATE TRIGGER trg_board_posts_delete_notifications AFTER DELETE ON board_posts FOR EACH ROW EXECUTE FUNCTION delete_target_notifications('post');
CREATE TRIGGER trg_documents_delete_notifications   AFTER DELETE ON documents   FOR EACH ROW EXECUTE FUNCTION delete_target_notifications('document');

-- 회사 시간대 이름 검사 (잘못된 이름이면 AT TIME ZONE이 오류를 낸다)
CREATE OR REPLACE FUNCTION check_timezone() RETURNS trigger AS $$
BEGIN
    PERFORM now() AT TIME ZONE NEW.timezone;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER trg_organizations_check_timezone BEFORE INSERT OR UPDATE OF timezone ON organizations
    FOR EACH ROW EXECUTE FUNCTION check_timezone();

-- 회사에서 빠지면(organization_id가 NULL이 되면, 회사 삭제 포함) 직급·팀을 비운다
CREATE OR REPLACE FUNCTION clear_org_fields() RETURNS trigger AS $$
BEGIN
    IF NEW.organization_id IS NULL AND OLD.organization_id IS NOT NULL THEN
        NEW.position := NULL;
        NEW.team := NULL;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER trg_users_clear_org_fields BEFORE UPDATE OF organization_id ON users
    FOR EACH ROW EXECUTE FUNCTION clear_org_fields();

-- 대화가 지워지면 LangGraph 체크포인트도 지운다 (PostgresSaver.setup()이 만든 테이블이 있을 때만)
CREATE OR REPLACE FUNCTION delete_chat_checkpoints() RETURNS trigger AS $$
DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY['checkpoints', 'checkpoint_blobs', 'checkpoint_writes'] LOOP
        IF to_regclass('public.' || t) IS NOT NULL THEN
            EXECUTE format('DELETE FROM public.%I WHERE thread_id = $1', t) USING OLD.id::text;
        END IF;
    END LOOP;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER trg_chats_delete_checkpoints AFTER DELETE ON chats FOR EACH ROW EXECUTE FUNCTION delete_chat_checkpoints();
```

## API ↔ 테이블 매핑

API와 각 API가 쓰는 테이블·처리 순서는 `api_specification.md`에 있다. 여러 테이블을 한 번에 바꾸는 API는 트랜잭션으로 묶는다:

| API | 한 트랜잭션에서 하는 일 |
| --- | --- |
| POST /api/organizations | organizations INSERT, users(organization_id, position) UPDATE, projects INSERT (회사 프로젝트), project_members INSERT |
| POST /api/organizations/me/join-requests/{id}/accept, POST /api/me/join-requests/{id}/accept | organization_join_requests UPDATE, users UPDATE, project_members INSERT (회사 프로젝트) |
| DELETE /api/organizations/me/members/{user_id}, POST /api/organizations/me/leave | users(organization_id) UPDATE, project_members DELETE, notifications DELETE |
| POST /api/projects | projects INSERT, project_members INSERT (PM + 멤버), chats INSERT (멤버마다 프로젝트 대화) |
| POST /api/projects/{id}/tasks · posts · documents | 대상 INSERT, notifications INSERT (멤버 전원) |
| DELETE /api/tasks/{id} · posts/{id} · documents/{id} | 대상 DELETE, notifications DELETE (`target_type`, `target_id`) |
| POST /api/auth/refresh | refresh_tokens UPDATE (폐기) + INSERT (새 토큰) |
| 메일 저장 (웹훅 워커) | emails, email_recipients, email_attachments INSERT, (같은 프로젝트 멤버의 메일이면) chats INSERT (대화가 없을 때), messages INSERT, emails.project_id UPDATE |

## 참고

- 대화를 삭제할 때 DB의 CASCADE는 checkpointer 데이터까지 지우지 않으므로, `checkpointer.delete_thread(chat_id)`를 따로 호출해야 한다.
- ERD 그림(`erd.svg`)은 스크립트로 만들었다. 테이블이 바뀌면 그림도 다시 만들어야 한다. 지금 그림은 SQLite 때 것이라 `document_chunks`가 없고 `users`·`llm_usage` 컬럼이 다르다.
