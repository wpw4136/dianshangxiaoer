from typing import Any

import httpx

from gange.app.conf import settings
from gange.clients import http
from gange.clients.errors import extract_detail
from gange.domain.state import DialogueState
from gange.task.action.base import Action, ActionResult


class LookupLogisticsAction(Action):
    name = "action_lookup_logistics"

    async def run(
            self,
            state: DialogueState,
            action_kwargs: dict[str, Any],
    ) -> ActionResult:
        order_number = state.task_state.active.slots.get(
            "order_number"
        )
        url = f"{settings.commerce_api_base_url}/orders/{order_number}/logistics"

        try:
            response = await http.http_client.get(url)
        except httpx.HTTPError:
            return ActionResult(slot_updates={
                "tracking_number": "",
                "logistics_company": "",
                "logistics_status": "",
                "logistics_error": "物流查询服务暂时不可用，请稍后再试。",
            })

        # 订单不存在（404）或暂无物流信息时，直接把服务端的说明展示给用户
        if response.status_code != 200:
            detail = extract_detail(response, "物流查询失败")
            return ActionResult(slot_updates={
                "tracking_number": "",
                "logistics_company": "",
                "logistics_status": "",
                "logistics_error": detail,
            })

        payload = response.json().get("data") or {}

        # status_desc 自带句号，模板里还会再补一个，这里先去掉避免「。。」
        logistics_status = (
            payload.get("status_desc")
            or payload.get("status")
            or "未知"
        ).rstrip("。")

        # 可以把payload返回的数据交给大模型进行摘要生成，润色，再交给ActionResult

        return ActionResult(slot_updates={
            "tracking_number": (
                    payload.get("tracking_number")
                    or "未知"
            ),
            "logistics_company": (
                    payload.get("logistics_company")
                    or "未知"
            ),
            "logistics_status": logistics_status,
            "logistics_error": "",
        })
