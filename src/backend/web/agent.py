from fastapi import APIRouter
import service as srv

router = APIRouter()

@router.get("/common-question/{user_id}/{thread_id}/{user_question}")
def answer_user_question(user_id, thread_id, user_question):
    return srv.ai(user_id, thread_id, user_question)
