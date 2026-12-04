from typing import Any

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

from gange.domain.messages import UserMessage, BotMessage
from gange.domain.state import DialogueState
from gange.prompts.history_builder import HistoryBuilder
from gange.prompts.loader import load_prompt


class ChitchatResponder:
    """闲聊轨道：直接用大模型生成一句自然的回复。"""

    def __init__(self, llm: Any) -> None:
        self.llm = llm

    async def respond(
        self,
        state: DialogueState,
        user_message: UserMessage,
    ) -> BotMessage:
        prompt = PromptTemplate.from_template(
            load_prompt('chitchat_respond'),
            template_format='jinja2',
        )
        chain = prompt | self.llm | StrOutputParser()

        session = (
            state.shared_state.sessions[-1]
            if state.shared_state.sessions
            else None
        )
        text = await chain.ainvoke({
            "history": HistoryBuilder.build(session.turns) if session else "",
            "user_message": HistoryBuilder.render_user_message(user_message),
        })
        return BotMessage(text=text.strip())
