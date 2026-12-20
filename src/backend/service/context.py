from dataclasses import dataclass

from psycopg import Connection

from data.project import get_project_organization

@dataclass
class Ctx:
    db: Connection
    user_id: str
    organization_id: str | None     # 개인 프로젝트는 None
    project_id: str

def get_context(db, user_id, project_id) -> Ctx:
    """에이전트에 넘길 Ctx를 만든다.
    권한 검사는 하지 않으므로 check_project_access를 통과한 뒤에 호출한다."""
    project = get_project_organization(db, project_id)
    return Ctx(
        db=db,
        user_id=user_id,
        organization_id=project["organization_id"],
        project_id=project_id,
    )