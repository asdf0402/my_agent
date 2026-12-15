import anthropic

client = anthropic.Anthropic()

# def router(user_message):

#     message = client.messages.create(
#         model="claude-haiku-5-5",
#         max_tokens=1000,
#         messages=[
#             {
#                 "role": "user",
#                 "content": user_message,
#             }
#         ],
#     )

#     for block in message.content:
#         if block.type == "text":
#             return block.text

# Anthropic 관리형 Skills 목록 조회
skills = client.skills.list(source="anthropic")

for skill in skills.data:
    print(f"{skill.id}: {skill.display_name}")