from pydantic import BaseModel

class user_message(BaseModel):
    user_message: str

class project_form(BaseModel):
    project_name: str
    project_description: str
    project_guideline: str