from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from gange.domain.state import DialogueState


@dataclass
class ActionResult:
    slot_updates: dict[str, Any] = field(default_factory=dict)

# 抽象类
class Action(ABC):
    name: str
    # 抽象方法，没有方法体的方法，子类必须重写run方法
    @abstractmethod
    async def run(
        self,
        state: DialogueState,
        action_kwargs: dict[str, Any],
    ) -> ActionResult:
        pass