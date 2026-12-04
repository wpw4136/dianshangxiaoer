from gange.domain.messages import UserMessage, BotMessage
from gange.domain.state import DialogueState
from gange.task.command.models import Command
from gange.task.command.processor import CommandProcessor
from gange.task.flow.executor import FlowExecutor
from gange.task.flow.models import FlowCatalog
from gange.task.lifecycle.responder import TaskLifecycleResponder


class TaskHandler:
    def __init__(
        self,
        command_processor: CommandProcessor,
        flows: FlowCatalog,
        flow_executor: FlowExecutor,
        lifecycle_responder: TaskLifecycleResponder,
    ) -> None:
        self.command_processor = command_processor
        self.flows = flows
        self.flow_executor = flow_executor
        self.lifecycle_responder = lifecycle_responder

    async def handle(
        self,
        commands: list[Command],
        state: DialogueState,
        user_message: UserMessage,
    ) -> list[BotMessage]:
        events = self.command_processor.run(
            commands,
            state,
            self.flows,
        )
        messages = self.lifecycle_responder.respond(events)
        messages.extend(
            await self.flow_executor.run_task(
                state,
                self.flows,
                user_message,
            )
        )
        return messages