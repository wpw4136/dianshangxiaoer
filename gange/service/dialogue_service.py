from gange.domain.messages import UserMessage, ProcessResult, BotMessage
from gange.domain.state import DialogueState
from gange.engine.dialogue_engine import DialogueEngine
from gange.repsoitory.dialogue_state_repository import DialogueStateRepository


class DialogueService:
    def __init__(
            self,
            dialogue_state_repository: DialogueStateRepository,
            dialogue_engine: DialogueEngine,
    ) -> None:
        self.dialogue_state_repository = dialogue_state_repository
        self.dialogue_engine = dialogue_engine

    async def process_message(
        self,
        user_message: UserMessage,
    ) -> ProcessResult:
        state = await self.dialogue_state_repository.load_state(
            user_message.sender_id
        )

        process_result = await self.dialogue_engine.process_message(
            state,
            user_message,
        )

        await self.dialogue_state_repository.save_state(state)
        return process_result

    async def load_history(
        self,
        sender_id: str,
    ) -> DialogueState:
        return await self.dialogue_state_repository.load_state(sender_id)


def collect_history_messages(state: DialogueState) -> list[dict]:
    """把 state 里所有 session 的 turn 摊平成 user/bot 交替的消息列表。

    role 为 user 或 bot，便于前端直接按聊天记录渲染。
    """
    messages: list[dict] = []
    for session in state.shared_state.sessions:
        for turn in session.turns:
            user_message: UserMessage = turn.user_message
            if user_message.text or user_message.object:
                messages.append({
                    "role": "user",
                    "text": user_message.text,
                    "object": user_message.object,
                })
            for bot_message in turn.bot_messages:
                messages.append({
                    "role": "bot",
                    "text": bot_message.text,
                    "object": bot_message.object,
                })
    return messages

