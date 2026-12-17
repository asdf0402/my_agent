import anthropic
from dotenv import load_dotenv
import json

#환경변수 로드
load_dotenv()

client = anthropic.Anthropic()

MODELS = ("haiku", "sonnet", "opus")

def router(user_message: str) -> str:
    ROUTER_PROMPT = f"""
    # 지침
    사용자 질문의 난이도 파악하기.
    쉬운 질문은 haiku, 예) 안녕!, 78+12는?
    왠만한 질문들은 sonnet, 
    복잡한 질문은 opus 예) 현재 프로젝트 상황을 고려해서 다음 업무를 진행해줘
    사용자 질문: {user_message}
    
    # 출력 형식
    haiku, sonnet, opus 세 단어 중 하나. 다른 말 금지
    """
    
    res = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=10,                       # 한 단어면 충분
        system=ROUTER_PROMPT,                # 지침은 system으로
        messages=[{"role": "user", "content": user_message}],
    )
    text = res.content[0].text.strip().lower()
    for m in MODELS:
        if m in text:
            return m
    return "sonnet"                          # 이상한 답이 오면 기본값

def make_title(user_message): 
    message = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=1000,
        messages=[
            {
                "role": "user",
                "content": f"사용자 메세지: {user_message}, 이 메세지의 제목 좀 만들어줘 간단하게 몇 단어로"
            }
        ],
    )
    for block in message.content:
        if block.type == "text":
            return block.text