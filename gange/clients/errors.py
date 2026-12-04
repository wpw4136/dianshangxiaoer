"""电商服务调用结果的通用处理工具。"""


def extract_detail(response, default: str) -> str:
    """从电商服务的错误响应里取出 detail 文案。

    FastAPI 的异常体形如 {"detail": "订单 A1001 不存在。"}，
    解析失败或没有 detail 时退回默认文案。
    """
    try:
        payload = response.json()
    except Exception:
        return default

    if isinstance(payload, dict):
        return payload.get("detail") or default
    return default
