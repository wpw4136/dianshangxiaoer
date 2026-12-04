"""聚焦对象与流程槽位之间的映射。

对象消息（用户点了订单卡片/商品卡片）本身不带业务意图，
真正落到哪个槽位取决于对象的类型，这里集中维护这份映射。
"""

from gange.domain.state import FocusedObject

# 对象类型 -> 对应的槽位名
OBJECT_TYPE_TO_SLOT: dict[str, str] = {
    "order": "order_number",
    "product": "product_id",
}


def focused_object_slot(focused_object: FocusedObject | None) -> tuple[str, str] | None:
    """返回 (槽位名, 槽位值)，无法映射时返回 None。"""
    if focused_object is None or not focused_object.id:
        return None

    slot_name = OBJECT_TYPE_TO_SLOT.get(focused_object.type)
    if slot_name is None:
        return None

    return slot_name, focused_object.id
