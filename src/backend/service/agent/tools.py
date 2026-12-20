from langchain_core.tools import tool
from langgraph.prebuilt import ToolRuntime
import json
from data.project import get_project_information
from service.auth import check_project_access
from service.context import Ctx
#no1. web search
web_search = {"type": "web_search_20260318", "name": "web_search", "max_uses": 5}

#no2. 
web_fetch = {"type": "web_fetch_20260318", "name": "web_fetch",  "max_uses": 3}


#no2. get project information
@tool
def get_current_project(runtime: ToolRuntime[Ctx]):
    """현재 프로젝트의 최신 정보(설명, 가이드라인, 상태, 기간, 멤버, 진행 중인 업무, 열린 이슈, 문서 목록)를 조회한다.
    프로젝트 대화를 처음 시작할 때 한 번만 호출한다. 이후 변경 사항은 따로 전달되므로 다시 호출하지 않는다."""

    db = runtime.context.db
    user_id = runtime.context.user_id
    project_id = runtime.context.project_id

    denied = check_project_access(db, user_id, project_id)
    if denied:
        return denied

    project_information = get_project_information(db, user_id, project_id)

    return json.dumps(project_information, ensure_ascii=False)

#no3. update project
@tool(extra)
def update_project(changes, runtime: ToolRuntime):
    "현재 프로젝트에 대한 정보를 요청하면 이 도구를 이용해 변경한다."
    

#no4. prompt for code
def coding():
    "코딩을 위한 프롬프트를 제공한다"
    pass

#no5. make docs
@tool 
def make_docs(user_message):
    "사용자 요청에 대한 알맞는 문서를 생성한다"
    pass

#no6. modify docs
@tool 
def modify_docs(user_message):
    "문서를 변경하는 도구"
    pass

#no7. search docs in rag
@tool
def search_docs(user_message):
    "프로젝트 rag 안에서 사용자 요청에 대해 알맞는 문서 찾기"
    pass

#no8. deep research
@tool
async def deep_research(topic: str, context: str = "") -> str:
    """여러 출처를 비교해야 하는 깊은 조사가 필요할 때 쓴다. 시장·기술 동향, 경쟁사 비교, 근거 있는 보고서 등.
    간단한 사실 하나는 이 툴 대신 web_search를 쓴다.
    context에는 조사에 필요한 프로젝트 배경을 짧게 넣는다."""
    pass

my_tools = [get_current_project, update_project, coding, make_docs, modify_docs, search_docs]
server_tools = [{"type": "web_search_20260318", "name": "web_search", "max_uses": 5}]