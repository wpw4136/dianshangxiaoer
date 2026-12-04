import json
from dataclasses import asdict

from gange.domain.messages import UserMessage, MessageType, BotMessage, MessageObject
from gange.domain.state import Turn


class HistoryBuilder:
    @staticmethod
    def build(turns: list[Turn]) -> str:
        messages: list[str] = []

        for turn in turns:
            user_message = HistoryBuilder.render_user_message(
                turn.user_message
            )
            messages.append(f"USER: {user_message}")

            for bot_message in turn.bot_messages:
                rendered_bot_message = (
                    HistoryBuilder._render_bot_message(
                        bot_message
                    )
                )
                messages.append(
                    f"BOT: {rendered_bot_message}"
                )

        return "\n".join(messages)

    @staticmethod
    def render_user_message(
        user_message: UserMessage,
    ) -> str:
        if user_message.type is MessageType.TEXT:
            return HistoryBuilder._render_text(
                user_message.text
            )
        return HistoryBuilder._render_object(
            user_message.object
        )

    @staticmethod
    def _render_bot_message(
        bot_message: BotMessage,
    ) -> str:
        if bot_message.text:
            return HistoryBuilder._render_text(
                bot_message.text
            )
        return HistoryBuilder._render_object(
            bot_message.object
        )

    @staticmethod
    def _render_text(text: str) -> str:
        return text.strip()

    @staticmethod
    def _render_object(
        message_object: MessageObject,
    ) -> str:
        return json.dumps(
            asdict(message_object),
            ensure_ascii=False,
        )