import uuid
from dataclasses import asdict

from fastapi import APIRouter, Depends, Query

from gange.app.dependencies import get_dialogue_service
from gange.app.schemas import (
    ChatRequest,
    ChatResponse,
    ChatMessage,
    ChatObject,
    HistoryMessage,
    HistoryResponse,
)
from gange.domain.messages import UserMessage, ProcessResult, MessageType, MessageObject
from gange.service.dialogue_service import DialogueService, collect_history_messages

chat_router = APIRouter(prefix="/api",tags=["聊天接口"])
@chat_router.post("/chat")
async def chat(chat_request:ChatRequest,
               dialogue_service:DialogueService=Depends(get_dialogue_service))->ChatResponse:
    # todo 调用业务类
    process_result = await dialogue_service.process_message(_build_user_message(chat_request))
    return _build_chat_response(process_result)


@chat_router.get("/chat/history")
async def chat_history(sender_id: str = Query(..., description="发送者ID"),
                       dialogue_service: DialogueService = Depends(get_dialogue_service)) -> HistoryResponse:
    state = await dialogue_service.load_history(sender_id)
    return HistoryResponse(
        sender_id=sender_id,
        messages=[_build_history_message(item) for item in collect_history_messages(state)],
    )

def _build_user_message(chat_request: ChatRequest) -> UserMessage:
    return UserMessage(
        sender_id=chat_request.sender_id,
        message_id=chat_request.message_id if chat_request.message_id else str(uuid.uuid4()),
        type=MessageType.TEXT if chat_request.text else MessageType.OBJECT,
        text=chat_request.text,
        object=MessageObject(
            type=chat_request.object.type,
            id=chat_request.object.id,
            title=chat_request.object.title,
            attributes=chat_request.object.attributes
        ) if chat_request.object else None
    )


def _build_chat_response(process_result: ProcessResult) -> ChatResponse:
    return ChatResponse(
        sender_id=process_result.sender_id,
        message_id=process_result.message_id,
        messages=[ChatMessage(
            text=message.text,
            object=ChatObject(**asdict(message.object)) if message.object else None
        ) for message in process_result.messages]
    )


def _build_history_message(item: dict) -> HistoryMessage:
    return HistoryMessage(
        role=item["role"],
        text=item["text"],
        object=ChatObject(**asdict(item["object"])) if item["object"] else None,
    )
