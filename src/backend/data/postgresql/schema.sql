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

-- 사람 한 명(계정). 가입 방법과 상관없는 정보만 둔다. 다른 테이블의 user_id는 모두 여기를 가리킨다.
-- 가입하면 users나 oauth_users 중 한 곳에 줄이 하나 더 생긴다.
CREATE TABLE accounts (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username          TEXT NOT NULL,
    organization_id   UUID REFERENCES organizations(id) ON DELETE SET NULL,
    -- employee: 일반 직원, leader: 팀장급, owner: 회사 관리자 (회사마다 최소 한 명)
    position          TEXT CHECK (position IN ('employee', 'leader', 'owner')),
    team              TEXT CHECK (team IN ('development', 'design', 'planning', 'marketing', 'sales',
                                           'hr', 'finance', 'operations', 'support', 'management')),
    active_connection_mail_id UUID,   -- 지금 켜 둔 메일 연동. FK는 connection_mails 아래에서 건다
    deactivated_at    TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- 회사가 없으면 직급·팀도 없다 (회사에서 빠질 때 트리거가 비운다)
    CHECK (organization_id IS NOT NULL OR (position IS NULL AND team IS NULL))
);
-- 회사 직원 목록, 회사 관리자(owner) 찾기
CREATE INDEX idx_accounts_org_position ON accounts (organization_id, position);

-- 이메일·비밀번호로 가입한 사람
CREATE TABLE users (
    account_id        UUID PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE,
    email             TEXT NOT NULL UNIQUE CHECK (email = lower(email)),
    password_hash     TEXT NOT NULL,
    email_verified_at TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 소셜 로그인으로 가입한 사람. 이메일이 같아도 가입 방법이 다르면 다른 계정이라 email에 UNIQUE를 걸지 않는다
CREATE TABLE oauth_users (
    account_id        UUID PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE,
    provider          TEXT NOT NULL CHECK (provider IN ('google', 'microsoft', 'naver')),
    provider_user_id  TEXT NOT NULL,
    email             TEXT NOT NULL CHECK (email = lower(email)),
    email_verified_at TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (provider, provider_user_id)
);
CREATE INDEX idx_oauth_users_email ON oauth_users (email);

CREATE TABLE refresh_tokens (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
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

CREATE TABLE auth_tokens (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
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
    user_id         UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    kind            TEXT NOT NULL DEFAULT 'request' CHECK (kind IN ('request', 'invite')),
    invited_by      UUID REFERENCES accounts(id) ON DELETE SET NULL,
    status          TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'rejected')),
    decided_by      UUID REFERENCES accounts(id) ON DELETE SET NULL,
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
    created_by      UUID REFERENCES accounts(id) ON DELETE SET NULL,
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
    user_id     UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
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
    created_by   UUID REFERENCES accounts(id) ON DELETE SET NULL,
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
    created_by  UUID REFERENCES accounts(id) ON DELETE SET NULL,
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
    user_id     UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    project_id  UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    target_type TEXT NOT NULL CHECK (target_type IN ('post', 'task', 'document')),
    target_id   UUID NOT NULL,
    event       TEXT NOT NULL CHECK (event IN ('created', 'assigned', 'updated')),
    actor_id    UUID REFERENCES accounts(id) ON DELETE SET NULL,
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
    user_id      UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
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
    created_by   UUID REFERENCES accounts(id) ON DELETE SET NULL,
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

-- 메일 연동. Gmail·Outlook은 하나씩, 전달 주소(forward)는 여러 개. 켜 두는 것은 accounts.active_connection_mail_id 하나다
CREATE TABLE connection_mails (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id           UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    provider          TEXT NOT NULL CHECK (provider IN ('gmail', 'outlook', 'forward')),
    email_address     TEXT NOT NULL CHECK (email_address = lower(email_address)),   -- forward면 우리가 만든 전달 주소
    label             TEXT,   -- 전달 주소를 구분하려고 사용자가 붙인 이름
    access_token_enc  TEXT,
    refresh_token_enc TEXT,
    token_expires_at  TIMESTAMPTZ,
    sync_cursor       TEXT,
    status            TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'expired', 'revoked')),
    last_synced_at    TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (id, user_id),
    -- 전달 주소는 토큰이 없다. Gmail·Outlook은 연결 중(active)이면 토큰이 있어야 하고, 끊으면(revoked) 지운다
    CHECK (
        (provider = 'forward' AND access_token_enc IS NULL AND refresh_token_enc IS NULL
                              AND token_expires_at IS NULL AND sync_cursor IS NULL)
        OR
        (provider <> 'forward' AND (status <> 'active'
                                    OR (access_token_enc IS NOT NULL AND refresh_token_enc IS NOT NULL)))
    )
);
-- Gmail·Outlook은 사람마다 하나씩
CREATE UNIQUE INDEX uq_connection_mails_provider ON connection_mails (user_id, provider) WHERE provider <> 'forward';
-- 전달 주소는 누구 것인지 찾아야 하니 겹치지 않는다. Gmail·Outlook 주소는 여러 계정이 같이 연동할 수 있다
CREATE UNIQUE INDEX uq_connection_mails_forward ON connection_mails (email_address) WHERE provider = 'forward';
CREATE INDEX idx_connection_mails_address ON connection_mails (email_address);

-- 켜 둔 연동은 내 것이어야 한다. 연동을 지우면 그 컬럼만 NULL
ALTER TABLE accounts ADD FOREIGN KEY (active_connection_mail_id, id)
    REFERENCES connection_mails (id, user_id) ON DELETE SET NULL (active_connection_mail_id);
CREATE INDEX idx_accounts_active_connection_mail ON accounts (active_connection_mail_id) WHERE active_connection_mail_id IS NOT NULL;

CREATE TABLE emails (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    source              TEXT NOT NULL CHECK (source IN ('gmail', 'outlook', 'forward')),
    connection_mail_id  UUID NOT NULL,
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
    -- 연동은 그 메일 주인의 것이어야 한다
    FOREIGN KEY (connection_mail_id, user_id) REFERENCES connection_mails (id, user_id) ON DELETE CASCADE,
    -- 전달 메일은 받기만 한다
    CHECK (source <> 'forward' OR direction = 'in')
);
CREATE UNIQUE INDEX uq_emails_provider ON emails (connection_mail_id, provider_message_id) WHERE source <> 'forward';
CREATE UNIQUE INDEX uq_emails_forward ON emails (connection_mail_id, message_id_header) WHERE source = 'forward';
-- 켜 둔 연동의 메일 목록
CREATE INDEX idx_emails_connection_sent ON emails (connection_mail_id, sent_at DESC);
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
    user_id     UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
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
    user_id       UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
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
    user_id           UUID PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE,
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
    FROM accounts a LEFT JOIN organizations o ON o.id = a.organization_id
    WHERE a.id = uid;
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
CREATE TRIGGER trg_accounts_updated_at      BEFORE UPDATE ON accounts         FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_users_updated_at         BEFORE UPDATE ON users            FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_oauth_users_updated_at   BEFORE UPDATE ON oauth_users      FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_connection_mails_updated_at BEFORE UPDATE ON connection_mails FOR EACH ROW EXECUTE FUNCTION set_updated_at();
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
CREATE TRIGGER trg_accounts_delete_personal_projects BEFORE DELETE ON accounts FOR EACH ROW EXECUTE FUNCTION delete_personal_projects();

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
CREATE TRIGGER trg_accounts_clear_org_fields BEFORE UPDATE OF organization_id ON accounts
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
