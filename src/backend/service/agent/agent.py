from langgraph.graph import StateGraph, END, START, MessagesState
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.store.memory import InMemoryStore
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_anthropic import ChatAnthropic
from langgraph.prebuilt import ToolNode, tools_condition

from data.postgresql.db_conn import checkpoint_pool
from . import sdk
from .tools import my_tools, server_tools

#llm 
fable = ChatAnthropic(
    model="claude-fable-5-2",
    thinking={"type": "adaptive"},
    effort="medium",
    # reasoning_effort=,
    # max_tokens=,
    # timeout=,
    # max_retries=,
    # base_url="...",
    # Refer to API reference for full list of parameters
).bind_tools(my_tools + server_tools)

opus = ChatAnthropic(
    model="claude-opus-5-5",
    thinking={"type": "adaptive"},
    effort="medium",
    # max_tokens=,
    # timeout=,
    # max_retries=,
    # base_url="...",
    # Refer to API reference for full list of parameters
).bind_tools(my_tools + server_tools)

sonnet = ChatAnthropic(
    model="claude-sonnet-5-5",
    thinking={"type": "adaptive"},
    effort="medium",
    # max_tokens=,
    # timeout=,
    # max_retries=,
    # base_url="...",
    # Refer to API reference for full list of parameters
).bind_tools(my_tools + server_tools)

haiku = ChatAnthropic(
    model="claude-haiku-5-5",
    thinking={"type": "adaptive"},
    effort="medium"
    # max_tokens=,
    # timeout=,
    # max_retries=,
    # base_url="...",
    # Refer to API reference for full list of parameters
).bind_tools(my_tools + server_tools)


#define state
class MyState(MessagesState):
    status: str     #new | existing | old
    title: str
    mode: str   # auto | haiku | sonnet | opus | fable
    user_message: str
    is_project: bool
    llm: str
    answer: str

#preprocessing
def node_preprocessing(state: MyState):
    current_mode = state["mode"]
    current_status = state["status"]
    is_project = state["is_project"]
    current_title = state.get("title", "")
    user_message = state["user_message"]

    if current_mode == "auto": 
        llm = sdk.router()
    else:
        llm = current_mode

    if current_title == "":
        title = sdk.make_title(user_message)

    if current_status == "new" and is_project:
        user_message += "get_current_project툴 호출하기"


    return {"title": title, "user_message": user_message, "llm": llm}

#agent
def node_agent(state: MyState):
    llm = state["llm"]
    if llm == "haiku": 
        llm = haiku
    elif llm == "sonnet": 
        llm = sonnet
    elif llm == "opus": 
        llm = opus
    elif llm == "fable":
        llm = fable

    system_message = ""
    human_message = state["messages"] + state["user_message"]
    ai_message = llm.invoke([SystemMessage(system_message), HumanMessage(human_message)])

    return {"messages": ai_message, "answer": ai_message.content}

#ToolNode
tools = ToolNode(my_tools)

#-----------------build agent------------------#
builder = StateGraph(MyState)

builder.add_node("node_preprocessing", node_preprocessing)
builder.add_node("node_agent", node_agent)
builder.add_node("tools", tools)

builder.add_edge(START, "node_preprocessing")
builder.add_edge("node_preprocessing", "node_agent")
builder.add_conditional_edges("node_agent", tools_condition)
builder.add_edge("tools", "node_agent") 


#short time memory
checkpointer = PostgresSaver(checkpoint_pool)
agent = builder.compile(checkpointer=checkpointer)

#long time memory
store = InMemoryStore()