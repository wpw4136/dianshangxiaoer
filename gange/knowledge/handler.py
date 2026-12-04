import asyncio

from gange.domain.messages import UserMessage, BotMessage
from gange.domain.state import DialogueState
from gange.knowledge.intents import KnowledgeIntent
from gange.knowledge.providers import KnowledgeChunk
from gange.knowledge.registry import KnowledgeProviderRegistry
from gange.knowledge.responder import KnowledgeResponder


class KnowledgeHandler:

    def __init__(self,
                 knowledge_intents: dict[str, KnowledgeIntent],
                 provider_registry: KnowledgeProviderRegistry,
                 knowledge_responder: KnowledgeResponder):
        self.knowledge_intents = knowledge_intents
        self.provider_registry = provider_registry
        self.knowledge_responder = knowledge_responder

    async def handle(self, intents: list[str], state: DialogueState, user_message: UserMessage) -> list[BotMessage]:
        # 只有校验通过的 intent 才会走到这里，这里再兜一次，避免出现 KeyError
        knowledge_intents: list[KnowledgeIntent] = [
            self.knowledge_intents[intent]
            for intent in intents
            if intent in self.knowledge_intents
        ]

        unique_provider_ids: list[str] = []
        for knowledge_intent in knowledge_intents:
            for provider_id in knowledge_intent.provider_ids:
                if provider_id not in unique_provider_ids:
                    unique_provider_ids.append(provider_id)

        if not unique_provider_ids:
            return await self._respond(user_message, state, [])

        results = await asyncio.gather(
            *[self._retrieve(provider_id, user_message, state) for provider_id in unique_provider_ids],
            return_exceptions=True,
        )

        chunks: list[KnowledgeChunk] = []
        for result in results:
            # 单个 provider 失败不影响其它 provider 的结果
            if isinstance(result, Exception):
                continue
            chunks.extend(result)

        return await self._respond(user_message, state, chunks)

    async def _retrieve(self,
                        provider_id: str,
                        user_message: UserMessage,
                        state: DialogueState) -> list[KnowledgeChunk]:
        provider = self.provider_registry.get(provider_id)
        if provider is None:
            return []
        return await provider.retrieve(user_message, state)

    async def _respond(self,
                       user_message: UserMessage,
                       state: DialogueState,
                       chunks: list[KnowledgeChunk]) -> list[BotMessage]:
        session = state.shared_state.sessions[-1] if state.shared_state.sessions else None
        turns = session.turns if session else []

        bot_message = await self.knowledge_responder.respond(user_message, turns, chunks)
        return [bot_message]
