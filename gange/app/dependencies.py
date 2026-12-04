from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from gange.clients import database
from gange.engine.builder import build_dailogue_engine
from gange.engine.dialogue_engine import DialogueEngine
from gange.service.dialogue_service import DialogueService
from gange.repsoitory.dialogue_state_repository import DialogueStateRepository


async def get_session():
    async with database.session_factory() as session:
        yield session

async def get_dialogue_repository(session: AsyncSession=Depends(get_session)):
    return DialogueStateRepository(session = session)

def init_dialogue_engine():
    global _dialogue_engine
    _dialogue_engine = build_dailogue_engine()

def get_dialogue_engine():
    return _dialogue_engine

async def get_dialogue_service(dialogue_repository:DialogueStateRepository=Depends(get_dialogue_repository),
        dialogue_engine:DialogueEngine=Depends(get_dialogue_engine)):
    return DialogueService(dialogue_state_repository=dialogue_repository, dialogue_engine=dialogue_engine)