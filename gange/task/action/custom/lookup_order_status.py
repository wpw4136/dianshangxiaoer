from typing import Any

import httpx

from gange.app.conf import settings
from gange.clients import http
from gange.clients.errors import extract_detail
from gange.domain.state import DialogueState
from gange.task.action.base import Action, ActionResult


class LookupOrderStatusAction(Action):
    name = "action_lookup_order_status"

    async def run(
        self,
        state: DialogueState,
        action_kwargs: dict[str, Any],
    ) -> ActionResult:
        order_number = state.task_state.active.slots.get(
            "order_number"
        )
        url = f"{settings.commerce_api_base_url}/orders/{order_number}/status"

        try:
            response = await http.http_client.get(url)
        except httpx.HTTPError:
            return ActionResult(slot_updates={
                "order_status": "",
                "order_summary": "",
                "order_error": "订单查询服务暂时不可用，请稍后再试。",
            })

        # 订单不存在等情况，电商服务会返回 404 与 {"detail": ...}
        if response.status_code != 200:
            detail = extract_detail(response, "订单查询失败")
            return ActionResult(slot_updates={
                "order_status": "",
                "order_summary": "",
                "order_error": detail,
            })

        payload = response.json().get("data") or {}

        # 该接口不一定返回金额，缺失时不要让整轮对话崩掉
        amount = payload.get("amount")
        order_summary = f"订单金额 ¥{amount}。" if amount else ""

        # status_desc 自带句号，模板里还会再补一个，这里先去掉避免「。。」
        order_status = (
            payload.get("status_desc")
            or payload.get("status")
            or "未知"
        ).rstrip("。")

        return ActionResult(slot_updates={
            "order_status": order_status,
            "order_summary": order_summary,
            "order_error": "",
        })
