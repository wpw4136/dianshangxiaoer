from gange.domain.state import DialogueState, TaskInstance
from gange.task.command.models import Command, StartFlowCommand, SetSlotsCommand, CancelTaskCommand, ResumeTaskCommand
from gange.task.flow.focused_object_slots import focused_object_slot
from gange.task.flow.models import FlowCatalog, Flow
from gange.task.flow.steps import StartFlowStep
from gange.task.lifecycle.models import TaskEvent, TaskStarted, TaskRef


class CommandProcessor:
    def run(
        self,
        commands: list[Command],
        state: DialogueState,
        flows: FlowCatalog,
    ) -> list[TaskEvent]:
        events: list[TaskEvent] = []
        for command in commands:
            event = self._apply(command, state, flows)
            if event is not None:
                events.append(event)
        return events

    def _apply(
            self,
            command: Command,
            state: DialogueState,
            flows: FlowCatalog,
    ) -> TaskEvent | None:
        if isinstance(command, StartFlowCommand):
            flow: Flow = flows.get_flow_by_id(command.flow)
            start_step: StartFlowStep = flow.get_start_step()

            task = TaskInstance(
                flow_id=command.flow,
                step_id=start_step.id
            )

            # 新任务开始时用当前聚焦对象预填槽位。
            # 否则「先发商品卡片、再说推荐」这类流程会因为槽位为空，
            # 在 start 步骤的条件分支上直接走错方向。
            # 只填该 flow 声明过的槽位，避免把无关对象的 id 塞进流程。
            object_slot = focused_object_slot(state.shared_state.focused_object)
            if object_slot is not None:
                slot_name, slot_value = object_slot
                declared_slot_names = {slot.name for slot in flow.slots}
                if slot_name in declared_slot_names:
                    task.slots[slot_name] = slot_value

            event: TaskEvent = state.task_state.start(task)
            return event

        if isinstance(command, SetSlotsCommand):
            state.task_state.active.slots.update(command.slots)
            return None

        if isinstance(command, CancelTaskCommand):
            event: TaskEvent = state.task_state.cancel(command.task_id)
            return event

        if isinstance(command, ResumeTaskCommand):
            event: TaskEvent = state.task_state.resume(command.task_id)
            return event
