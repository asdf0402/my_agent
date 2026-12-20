from pydantic import BaseModel

class user_message(BaseModel):
    user_message: str

    
class project_form(BaseModel):
    # project_id는 서버(data.make_project)가 만들어서 응답으로 돌려준다
    project_name: str
    project_description: str
    project_guideline: str

class agent_input(BaseModel):
    plan: bool
    mode: str
    code: bool
    search: bool
    user_message: str
