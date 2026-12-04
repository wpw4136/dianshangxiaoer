from gange.chitchat.responder import ChitChatResponder
from gange.domain.messages import UserMessage, BotMessage
from gange.domain.state import DialogueState


class ChitChatHandler:

    def __init__(self, chitchat_responder: ChitChatResponder):
        self.chitchat_responder = chitchat_responder

    async def handle(self, user_message: UserMessage, state: DialogueState) -> list[BotMessage]:
        bot_message = await self.chitchat_responder.respond(user_message, state.shared_state.create_session().turns)
        return [bot_message]
