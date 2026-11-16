from langgraph.graph import StateGraph, END, START, MessagesState
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_tavily import TavilySearch
from dotenv import load_dotenv

#환경변수 로드
load_dotenv()

#gpt
gpt_luna = ChatOpenAI(model="gpt-6-luna")


#define state
class MyState(MessagesState):
    user_question: str
    simple: str
    plan: str
    next_agent: str
    answer: str

#node_router
def node_router(state: MyState):
    user_question = state["messages"][-1].content

    system_message = """
    # 지침
    - 질문의 수준을 파악해서 간단한지 아닌지 판단해줘.
    - 출력 형식은 "simple", "complex" 두 단어 중 하나로 해줘.
    """

    human_message = f"user question: {user_question}"

    ai_message = gpt_luna.invoke([SystemMessage(system_message), HumanMessage(human_message)])

    if "simple" in ai_message.content:
        next_agent = "simple"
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

    system_message = ""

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


def ai(user_id, thread_id, user_question):
    config = {"configurable": {"thread_id": f"{thread_id}"}}

    end_state = graph.invoke({"messages": f"{user_question}"}, config=config)

    return end_state["answer"]
