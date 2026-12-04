from gange.task.action.custom.lookup_logistics import LookupLogisticsAction
from gange.task.action.custom.lookup_order_status import LookupOrderStatusAction
from gange.task.action.custom.recommend_similar_products import RecommendSimilarProductsAction
from gange.task.action.custom.submit_refund_application import SubmitRefundApplicationAction
from gange.task.action.registry import ActionRegistry


# todo 根据包扫描规则实现自动注册
def register_service_action(registry: ActionRegistry):
    registry.register_action(LookupLogisticsAction())
    registry.register_action(LookupOrderStatusAction())
    registry.register_action(SubmitRefundApplicationAction())
    registry.register_action(RecommendSimilarProductsAction())
