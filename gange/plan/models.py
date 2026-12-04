from dataclasses import dataclass, field
from enum import Enum

from gange.task.command.models import Command

# plan / models.py

# plan / models.py
@dataclass
class TaskTurnPlan:
    commands: list[Command] = field(default_factory=list)

    @classmethod
    def from_dict(cls, task_data: dict) -> "TaskTurnPlan":
        return cls(commands=[Command.from_dict(command_data)
                 for command_data in task_data.get('commands') or []])


@dataclass
class KnowledgeTurnPlan:
    intents: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, knowledge_data: dict) -> "KnowledgeTurnPlan":
        return KnowledgeTurnPlan(knowledge_data.get('intents') or [])


@dataclass
class ChitchatTurnPlan:
    pass


@dataclass
class TurnPlan:
    task: TaskTurnPlan | None = None
    knowledge: KnowledgeTurnPlan | None = None
    chitchat: ChitchatTurnPlan | None = None

    @classmethod
    def from_dict(cls, plan_data: dict) -> "TurnPlan":
        task_data = plan_data.get('task')
        knowledge_data = plan_data.get('knowledge')
        chitchat_data = plan_data.get('chitchat')

        return cls(
            task=TaskTurnPlan.from_dict(task_data)
                if task_data is not None else None,

            knowledge=KnowledgeTurnPlan.from_dict(knowledge_data)
                         if knowledge_data is not None else None,

            chitchat=ChitchatTurnPlan()
                       if chitchat_data is not None else None
        )


class ClarifyReason(Enum):
    MISSING_TRACK = "missing_track"
    MULTIPLE_TRACKS = "multiple_tracks"
    MISSING_TASK_COMMANDS = "missing_task_commands"
    MISSING_KNOWLEDGE_INTENT = "missing_knowledge_intent"
    MISSING_FOCUSED_OBJECT = "missing_focused_object"
    OBJECT_REQUIRES_INTENT = "object_requires_intent"
    INVALID_TASK_COMMAND = "invalid_task_command"
    UNKNOWN_KNOWLEDGE_INTENT = (
        "unknown_knowledge_intent"
    )

@dataclass
class TurnPlanValidationResult:
    valid: bool
    reason: ClarifyReason | None = None