from typing import Any

import httpx

from gange.app.conf import settings
from gange.clients import http
from gange.clients.errors import extract_detail
from gange.domain.state import DialogueState
from gange.task.action.base import Action, ActionResult


class SubmitRefundApplicationAction(Action):
    """调用电商服务真实提交退款申请。

    该动作不是幂等操作：请求超时或连接中断时结果未知，
    这里只把失败原因回填到槽位，交给用户决定是否重试，不在代码里自动重试。
    """

    name = "action_submit_refund_application"

    async def run(
        self,
        state: DialogueState,
        action_kwargs: dict[str, Any],
    ) -> ActionResult:
        slots = state.task_state.active.slots
        order_number = slots.get("order_number")
        reason = slots.get("refund_reason") or "用户未说明退款原因"

        url = f"{settings.commerce_api_base_url}/orders/{order_number}/refund-applications"

        try:
            response = await http.http_client.post(
                url,
                json={"reason": reason},
            )
        except httpx.HTTPError:
            return ActionResult(slot_updates={
                "refund_request_id": "",
                "refund_status": "",
                "refund_error": "退款申请提交失败，请稍后再试一次。",
            })

        # 404 订单不存在、409 已有进行中的退款申请，都直接把服务端说明展示给用户
        if response.status_code != 200:
            detail = extract_detail(response, "退款申请提交失败")
            return ActionResult(slot_updates={
                "refund_request_id": "",
                "refund_status": "",
                "refund_error": detail,
            })

        payload = response.json().get("data") or {}

        # status_desc 自带句号，模板里还会再补一个，这里先去掉避免「。。」
        refund_status = (
            payload.get("status_desc")
            or payload.get("status")
            or "退款申请已提交"
        ).rstrip("。")

        return ActionResult(slot_updates={
            "refund_request_id": payload.get("request_id") or "",
            "refund_status": refund_status,
            "refund_error": "",
        })
