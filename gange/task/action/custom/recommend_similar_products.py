from typing import Any

import httpx

from gange.app.conf import settings
from gange.clients import http
from gange.clients.errors import extract_detail
from gange.domain.state import DialogueState
from gange.task.action.base import Action, ActionResult


class RecommendSimilarProductsAction(Action):
    """相似商品推荐。

    电商服务当前没有提供"相似商品"接口，这里先查询当前商品自身的详情，
    把确定的信息告诉用户，并如实说明推荐能力尚未接入，
    避免流程因为 action 未注册直接抛异常。
    """

    name = "action_recommend_similar_products"

    async def run(
        self,
        state: DialogueState,
        action_kwargs: dict[str, Any],
    ) -> ActionResult:
        slots = state.task_state.active.slots
        product_id = slots.get("product_id")
        if not product_id:
            return ActionResult(slot_updates={
                "recommendation_summary": "请先选择一个商品，再继续咨询。",
            })

        url = f"{settings.commerce_api_base_url}/products/{product_id}"

        try:
            response = await http.http_client.get(url)
        except httpx.HTTPError:
            return ActionResult(slot_updates={
                "recommendation_summary": "商品信息暂时查询失败，请稍后再试。",
            })

        if response.status_code != 200:
            detail = extract_detail(response, "商品信息查询失败")
            return ActionResult(slot_updates={
                "recommendation_summary": detail,
            })

        payload = response.json().get("data") or {}
        title = payload.get("title") or product_id

        facts: list[str] = [f"当前商品是{title}"]
        price = payload.get("price")
        if price:
            facts.append(f"价格 ¥{price}")
        stock_status = payload.get("stock_status")
        if stock_status:
            facts.append(f"库存状态：{stock_status}")

        summary = "，".join(facts) + "。相似商品推荐能力还在接入中，暂时没法给出同类商品推荐。"

        return ActionResult(slot_updates={
            "recommendation_summary": summary,
        })
