import json
from abc import ABC, abstractmethod
from dataclasses import dataclass

from gange.app.conf import settings
from gange.clients import http as http_client
from gange.domain.messages import UserMessage
from gange.domain.state import DialogueState


@dataclass
class KnowledgeChunk:
    content: str = ""


class KnowledgeProvider(ABC):
    provider_id: str = ""

    @abstractmethod
    async def retrieve(self, user_message: UserMessage, state: DialogueState) -> list[KnowledgeChunk]:
        pass


class APIProductProvider(KnowledgeProvider):
    provider_id: str = "api.product"

    async def retrieve(self, user_message: UserMessage, state: DialogueState) -> list[KnowledgeChunk]:
        focused_object = state.shared_state.focused_object
        if focused_object is None or not focused_object.id:
            return [KnowledgeChunk(content="未获取到商品信息")]

        product_id = focused_object.id
        url = f"{settings.commerce_api_base_url}/products/{product_id}"

        try:
            response = await http_client.http_client.get(url)
        except Exception as exc:
            return [KnowledgeChunk(content=f"商品信息暂时查询失败：{exc}")]

        if response.status_code != 200:
            detail = _extract_detail(response, "商品信息查询失败")
            return [KnowledgeChunk(content=detail)]

        data = response.json().get("data")
        if not data:
            return [KnowledgeChunk(content="未获取到商品信息")]

        return [KnowledgeChunk(content=json.dumps(data, ensure_ascii=False, indent=2))]


class APIOrderProvider(KnowledgeProvider):
    provider_id: str = "api.order"

    async def retrieve(self, user_message: UserMessage, state: DialogueState) -> list[KnowledgeChunk]:
        focused_object = state.shared_state.focused_object
        if focused_object is None or not focused_object.id:
            return [KnowledgeChunk(content="未获取到订单信息")]

        order_id = focused_object.id
        order_url = f"{settings.commerce_api_base_url}/orders/{order_id}"
        logistics_url = f"{settings.commerce_api_base_url}/orders/{order_id}/logistics"

        try:
            order_info = await http_client.http_client.get(order_url)
        except Exception as exc:
            return [KnowledgeChunk(content=f"订单信息暂时查询失败：{exc}")]

        if order_info.status_code != 200:
            return [KnowledgeChunk(content=_extract_detail(order_info, "订单信息查询失败"))]

        order_detail = order_info.json().get("data") or {}

        logistics_detail: dict | str = "暂无物流信息"
        try:
            logistics_info = await http_client.http_client.get(logistics_url)
            if logistics_info.status_code == 200:
                logistics_detail = logistics_info.json().get("data") or logistics_detail
            else:
                logistics_detail = _extract_detail(logistics_info, "暂无物流信息")
        except Exception:
            # 物流信息拿不到不影响订单主体信息
            pass

        payload = {
            "order_detail": order_detail,
            "logistics_detail": logistics_detail,
        }
        return [KnowledgeChunk(content=json.dumps(payload, ensure_ascii=False, indent=2))]


class FAQProvider(KnowledgeProvider):
    provider_id = "faq.default"

    async def retrieve(
            self,
            user_message: UserMessage,
            state: DialogueState,
    ) -> list[KnowledgeChunk]:
        return [
            KnowledgeChunk(content="未检索到相关问题")
        ]


class RAGProvider(KnowledgeProvider):
    provider_id = "rag.default"

    async def retrieve(
            self,
            user_message: UserMessage,
            state: DialogueState,
    ) -> list[KnowledgeChunk]:
        return [
            KnowledgeChunk(content="未检索到相关信息")
        ]


def _extract_detail(response, default: str) -> str:
    """从电商服务的错误响应里取出 detail 文案。"""
    try:
        payload = response.json()
    except Exception:
        return default

    if isinstance(payload, dict):
        return payload.get("detail") or default
    return default
