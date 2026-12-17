import anthropic
from dotenv import load_dotenv
import json

#환경변수 로드
load_dotenv()

client = anthropic.Anthropic()

def router(user_message):

    ai_message = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=1000,
        messages=[
            {
                "role": "user",
                "content": user_message,
            }
        ],
    )
    for block in ai_message.content:
        if block.type == "text":
            return block.text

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