import asyncio

from pydantic import TypeAdapter
from sqlalchemy import select, insert
from sqlalchemy.ext.asyncio import AsyncSession

from gange.clients import database
from gange.domain.state import DialogueState
from gange.models.dialogue_state import DialogueStateRecord


DIALOGUE_STATE_ADAPTER = TypeAdapter(DialogueState)
class DialogueStateRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def load_state(
        self,
        sender_id: str,
    ) -> DialogueState:
        # select * from 表 where sender_id=1
        sql = select(DialogueStateRecord).where(DialogueStateRecord.sender_id == sender_id)
        result = await self.session.execute(sql)
        record = result.scalar_one_or_none()
        if record:
            state = DIALOGUE_STATE_ADAPTER.validate_json(record.state_json)
            return state
        else:
            return DialogueState(sender_id=sender_id)

    async def save_state(
        self,
        state: DialogueState,
    ) -> None:
        state_json = DIALOGUE_STATE_ADAPTER.dump_json(state).decode(encoding="utf-8")
        record = await self.session.scalar(
            select(DialogueStateRecord).where(DialogueStateRecord.sender_id == state.sender_id)
        )
        if record:
            record.state_json = state_json
        else:
            record = DialogueStateRecord(sender_id=state.sender_id, state_json=state_json)
            self.session.add(record)
        await self.session.commit()


if __name__ == '__main__':
    database.init_db_engine()

    async def test():
        async with database.session_factory() as session:
            repository = DialogueStateRepository(session)
            await repository.save_state(DialogueState(sender_id="1"))
        await database.close_db_engine()


    asyncio.run(test())
