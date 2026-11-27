from langgraph.graph import StateGraph, END, START, MessagesState
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_tavily import TavilySearch

from dotenv import load_dotenv
import json

#환경변수 로드
load_dotenv()

#gpt
gpt_luna = ChatOpenAI(model="gpt-6-luna")


#define state
class MyState(MessagesState):
    title: str
    user_question: str
    project_form: dict
    simple: str
    plan: str
    next_agent: str
    next_agent_task: str
    answer: str

#node_router
def node_router(state: MyState):
    user_question = state["messages"][-1].content
    title = state.get("title", "")
    if title == "":
        system_message = """
            # 지침
            - 질문 주제를 판단해서 채팅 제목을 지어줘. 
            - 질문의 수준을 파악해서 간단한지 아닌지 판단해줘.출력 혀식은 simple, normal, complex 셋 중 하나로만 해줘. 

            # 출력 형식
            JSON으로 해줘. 예시) {"title": "~~~", "next_agent": "simple"}
            """

        human_message = f"user question: {user_question}"

        ai_message = gpt_luna.invoke([SystemMessage(system_message), HumanMessage(human_message)])

        result = json.loads(ai_message.content)

        if "simple" in result["next_agent"]:
            next_agent = "simple"
        elif "normal" in result["next_agent"]:
            next_agent = "normal"
        elif "complex" in result["next_agent"]:
            next_agent = "complex"
        else:
            raise ValueError("routing error")
        
        return {"title": result["title"], "messages": ai_message, "user_question": user_question, "next_agent": next_agent}
    else:
        system_message = """
            #지침
            - 질문의 수준을 파악해서 간단한지 아닌지 판단해줘.출력 혀식은 simple, normal, complex 셋 중 하나로만 해줘. 
            """
        human_message = f"user question: {user_question}"

        ai_message = gpt_luna.invoke([SystemMessage(system_message), HumanMessage(human_message)])

        if "simple" in ai_message.content:
            next_agent = "simple"
        elif "normal" in ai_message.content:
            next_agent = "normal"
        elif "complex" in ai_message.content:
            next_agent = "complex"
        else:
            raise ValueError("routing error")
        return {"messages": ai_message, "user_question": user_question, "next_agent": next_agent}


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