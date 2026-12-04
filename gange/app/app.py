from contextlib import asynccontextmanager
from fastapi import FastAPI

from gange.clients.database import init_db_engine, close_db_engine
from gange.app.dependencies import init_dialogue_engine
from gange.clients.http import init_http_client,close_http_client
from gange.app.chat_router import chat_router
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_http_client()
    init_db_engine()
    init_dialogue_engine()
    yield
    await close_db_engine()
    await close_http_client()
app = FastAPI(title="智能客服后端接口",description="智能客服的两个接口描述",lifespan=lifespan)
app.include_router(chat_router)

