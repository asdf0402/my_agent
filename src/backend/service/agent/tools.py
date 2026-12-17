from langgraph.graph import StateGraph, END, START, MessagesState
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_tavily import TavilySearch
from langchain_anthropic import ChatAnthropic

from langgraph.prebuilt import ToolNode, tools_condition
from langchain_core.tools import tool


#no1. web search
tavily_tool = TavilySearch(max_results=3)

#no2. get project information
@tool
def get_current_project(user_id, project_id): 
    "현재 프로젝트에 대한 모든 정보를 조회하여 반환한다."
    pass

#no3. update project
@tool 
def update_project(user_id, project_id):
    "현재 프로젝트에 대한 상태를 변경한다."
    pass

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


tool_node = ToolNode([tavily_tool, 
                      get_current_project, 
                      update_project, 
                      make_docs, 
                      modify_docs, 
                      search_docs])