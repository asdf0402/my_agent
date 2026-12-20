from data.project import get_project_organization, get_user_organization, is_project_member


def check_project_access(db, user_id, project_id) -> str | None:
    """프로젝트 권한 검사. 통과하면 None, 막히면 거절 이유를 반환한다."""
    if project_id is None:
        return "프로젝트가 선택되지 않았습니다."

    project = get_project_organization(db, project_id)
    if project is None:
        return "프로젝트가 존재하지 않습니다."

    if project["organization_id"] is not None:
        user = get_user_organization(db, user_id)
        if user is None or user["organization_id"] != project["organization_id"]:
            return "이 프로젝트의 회사 소속이 아닙니다."

    if not is_project_member(db, project_id, user_id):
        return "이 프로젝트의 멤버가 아닙니다."

    return None
