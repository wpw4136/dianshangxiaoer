from typing import Any

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

from gange.domain.messages import UserMessage, BotMessage
from gange.domain.state import DialogueState
from gange.plan.models import ClarifyReason
from gange.prompts.history_builder import HistoryBuilder
from gange.prompts.loader import load_prompt


# 每种澄清原因对应的兜底话术。
# 大模型改写失败时直接返回这里的文本，保证澄清分支永远有回复。
CLARIFY_TEXTS: dict[ClarifyReason, str] = {
    ClarifyReason.MISSING_TRACK:
        "抱歉，我没太理解您的意思。您是想办理业务、咨询问题，还是随便聊聊呢？",
    ClarifyReason.MULTIPLE_TRACKS:
        "您好像同时提了几件事，方便一件一件说吗？我们先处理哪一件？",
    ClarifyReason.MISSING_TASK_COMMANDS:
        "我还需要再确认一下您想办理的业务，能说得具体一点吗？",
    ClarifyReason.MISSING_KNOWLEDGE_INTENT:
        "抱歉，我没太明白您想咨询哪方面的问题，可以再说详细一点吗？",
    ClarifyReason.MISSING_FOCUSED_OBJECT:
        "这个需要先确认对应的订单或商品，您可以把订单号或商品发给我吗？",
    ClarifyReason.OBJECT_REQUIRES_INTENT:
        "已经收到您发的对象了，请问您想查询它的什么信息，或者要办理什么业务呢？",
    ClarifyReason.INVALID_TASK_COMMAND:
        "抱歉，这个操作我暂时没法直接办理，能换个说法再描述一下您的需求吗？",
    ClarifyReason.UNKNOWN_KNOWLEDGE_INTENT:
        "这个问题我暂时还答不上来，您可以换个问法，或者直接转人工客服。",
}

DEFAULT_CLARIFY_TEXT = "抱歉，我没太理解您的意思，可以再说一遍吗？"


def clarify_text(reason: ClarifyReason | None) -> str:
    """取某个澄清原因对应的兜底话术。"""
    if reason is None:
        return DEFAULT_CLARIFY_TEXT
    return CLARIFY_TEXTS.get(reason, DEFAULT_CLARIFY_TEXT)


class ClarifyResponder:
    """澄清轨道：把系统的澄清意图改写成一句自然的中文回复。

    大模型改写只是锦上添花，任何异常都会退回固定话术，
    保证澄清分支一定返回一条消息，不会让整轮对话崩掉。
    """

    def __init__(self, llm: Any) -> None:
        self.llm = llm

    async def respond(
        self,
        user_message: UserMessage,
        state: DialogueState,
        reason: ClarifyReason | None,
    ) -> BotMessage:
        base_text = clarify_text(reason)

        try:
            prompt = PromptTemplate.from_template(
                load_prompt('clarify_respond'),
                template_format='jinja2',
            )
            chain = prompt | self.llm | StrOutputParser()

            session = (
                state.shared_state.sessions[-1]
                if state.shared_state.sessions
                else None
            )
            focused_object = state.shared_state.focused_object

            text = await chain.ainvoke({
                "reason": reason.value if reason else "",
                "clarify_message": base_text,
                "focused_object": (
                    f"{focused_object.type}:{focused_object.id}"
                    if focused_object else ""
                ),
                "history": HistoryBuilder.build(session.turns) if session else "",
                "user_message": HistoryBuilder.render_user_message(user_message),
            })
        except Exception:
            # 改写失败不影响主流程
            return BotMessage(text=base_text)

        text = (text or "").strip()
        return BotMessage(text=text or base_text)
