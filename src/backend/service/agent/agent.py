from langgraph.graph import StateGraph, END, START, MessagesState
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_tavily import TavilySearch
from langchain_anthropic import ChatAnthropic

import sdk

from dotenv import load_dotenv
import json

#환경변수 로드
load_dotenv()

#llm 
fable = ChatAnthropic(
    model="claude-fable-5-2",
    # reasoning_effort=,
    # max_tokens=,
    # timeout=,
    # max_retries=,
    # base_url="...",
    # Refer to API reference for full list of parameters
)

opus = ChatAnthropic(
    model="claude-opus-5-5",
    # reasoning_effort=,
    # max_tokens=,
    # timeout=,
    # max_retries=,
    # base_url="...",
    # Refer to API reference for full list of parameters
)

sonnet = ChatAnthropic(
    model="claude-sonnet-5-5",
    # reasoning_effort=,
    # max_tokens=,
    # timeout=,
    # max_retries=,
    # base_url="...",
    # Refer to API reference for full list of parameters
)

haiku = ChatAnthropic(
    model="claude-haiku-5-5",
    # reasoning_effort=,
    # max_tokens=,
    # timeout=,
    # max_retries=,
    # base_url="...",
    # Refer to API reference for full list of parameters
)


#define state
class MyState(MessagesState):
    status: str     #new | existing | old
    mode: str   # auto | haiku | sonnet | opus | fable
    user_question: str
    project_form: dict
    plan: str   # only use complex
    next_agent: str
    answer: str

#node_preprocessing: decision where to go
def node_preprocessing(state: MyState):
    current_mode = state["mode"]
    current_status = state["status"]
    user_message = state["user_message"][-1].content

    if current_mode == "auto": 
        next_agent = sdk.router()
    else:
        next_agent = current_mode

    if current_status == "new":
        project_prompt
        user_message = 


#routing fucntion
def router(state: MyState):
    return state["next_agent"]

#single agnet
def node_single_agent(state: MyState):
    user_question = state["user_question"]
    project_form = state.get("project_form", {})
    
    system_message = f"""
    # 역할
    너는 간단한 질문에 대한 대답을 하는 에이전트야. 길게 생각할 필요 없어.
    프로젝트에 대한 설명(없으면 무시): {project_form}
    """

    human_message = f"{user_question}"

    ai_message = gpt_luna.invoke([SystemMessage(system_message), HumanMessage(human_message)])

    return {"messages": ai_message, "answer": ai_message.content}

#complex
def node_planning(state: MyState):
    pass


#buil agent
builder = StateGraph(MyState)

builder.add_node("node_router", node_router)
builder.add_node("node_single_agent", node_single_agent)
builder.add_node("node_planning", node_planning)

builder.add_edge(START, "node_router")
builder.add_conditional_edges("node_router", router, {"simple": "node_single_agent", "complex": "node_planning"})
builder.add_edge("node_single_agent", END)
builder.add_edge("node_planning", END)

#short time memory
checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

#long time memory
store = InMemoryStore()