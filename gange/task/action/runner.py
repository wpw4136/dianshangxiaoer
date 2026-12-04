from dataclasses import field, dataclass
from typing import Any

from gange.domain.state import DialogueState
from gange.task.action.base import ActionResult, Action
from gange.task.action.registry import ActionRegistry

@dataclass
class ActionCall:
    action_name: str
    action_kwargs: dict[str, Any] = field(
        default_factory=dict
    )

class ActionRunner:
    def __init__(self, registry: ActionRegistry):
        self._registry = registry

    # 对外提供的方法，根据action值找到action对象，调用中台接口返回数据
    # 1 action_call: action类型步骤里面action属性值和args属性值
    # 2 state: 如果查询物流状态，从state的槽位获取订单号
    async def run(self,action_call: ActionCall,
                  state:DialogueState)->ActionResult:
        # 1 根据action值获取对应action对象
        action_name = action_call.action_name
        action:Action = self._registry.get_action(action_name)

        # 2 调用获取action对象的方法中台接口调用，得到结果
        # Action.run 是 async 方法，必须 await，否则拿到的是 coroutine 对象
        return await action.run(state=state,
                                action_kwargs=action_call.action_kwargs)
