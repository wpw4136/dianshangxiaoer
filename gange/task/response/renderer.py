from typing import Any

from jinja2 import Template
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

from gange.domain.messages import UserMessage, BotMessage
from gange.domain.state import DialogueState

from gange.task.response.models import (
    ResponseMode,
    ResponseTemplate,
)
from gange.prompts.history_builder import HistoryBuilder


class ResponseRenderer:
    def __init__(self, llm: Any | None = None) -> None:
        self.llm = llm

    async def render(
        self,
        template: ResponseTemplate,
        state: DialogueState,
        user_message: UserMessage | None = None,
    ) -> BotMessage:
        if template.mode is ResponseMode.STATIC:
            slots = (
                state.task_state.active.slots
                if state.task_state.active
                else {}
            )
            rendered_text = Template(
                template.text
            ).render(slots=slots)
            return BotMessage(text=rendered_text)

        if template.mode is ResponseMode.REPHRASE:
            slots = (
                state.task_state.active.slots
                if state.task_state.active
                else {}
            )
            rendered_text = Template(
                template.text
            ).render(slots=slots)
            text = await self._call_llm(
                template.prompt,
                state,
                user_message,
                current_response=rendered_text,
            )
            return BotMessage(text=text)

        if template.mode is ResponseMode.GENERATE:
            text = await self._call_llm(
                template.prompt,
                state,
                user_message,
            )
            return BotMessage(text=text)

    async def _call_llm(
            self,
            prompt_text: str,
            state: DialogueState,
            user_message: UserMessage,
            current_response: str = "",
    ) -> str:
        prompt = PromptTemplate.from_template(
            prompt_text,
            template_format="jinja2",
        )
        chain = prompt | self.llm | StrOutputParser()
        session = state.shared_state.sessions[-1]
        turns = session.turns if session else []
        return await chain.ainvoke({
            "history": HistoryBuilder.build(turns),
            "user_message": HistoryBuilder.render_user_message(
                user_message
            ),
            "current_response": current_response,
        })