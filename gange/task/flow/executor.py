from gange.domain.messages import UserMessage, BotMessage
from gange.domain.state import DialogueState
from gange.task.action.runner import ActionRunner, ActionCall
from gange.task.flow.conditions import ConditionEvaluator
from gange.task.flow.focused_object_slots import focused_object_slot
from gange.task.flow.links import StaticLink, ConditionalLink, FallbackLink
from gange.task.flow.models import FlowCatalog
from gange.task.flow.steps import StartFlowStep, ResponseFlowStep, CollectSlotStep, ActionFlowStep, EndFlowStep, FlowStep
from gange.task.response.renderer import ResponseRenderer


class FlowExecutor:
    def __init__(
            self,
            action_runner: ActionRunner,
            response_renderer: ResponseRenderer,
            condition_evaluator: ConditionEvaluator,
            max_steps_per_turn: int = 100,
    ) -> None:
        self.action_runner = action_runner
        self.response_renderer = response_renderer
        self.condition_evaluator = condition_evaluator
        self.max_steps_per_turn = max_steps_per_turn

    async def run_task(
        self,
        state: DialogueState,
        flows: FlowCatalog,
        user_message: UserMessage,
    ) -> list[BotMessage]:
        messages: list[BotMessage] = []

        for _ in range(self.max_steps_per_turn):
            task = state.task_state.active
            if task is None:
                return messages

            flow = flows.get_flow_by_id(task.flow_id)
            step = flow.get_step_by_id(task.step_id)

            if isinstance(step, StartFlowStep):
                self._advance(step, state)
                continue

            if isinstance(step, ResponseFlowStep):
                message = await self.response_renderer.render(
                    step.template,
                    state,
                    user_message=user_message,
                )
                messages.append(message)
                self._advance(step, state)
                continue

            if isinstance(step, CollectSlotStep):
                # 根据state和step信息去判定slot里面是否有需要的数据
                should_wait = await self._run_collect_step(step, state, user_message, messages)
                # 没有信息的时候就给用户提示
                if should_wait:
                    return messages
                else:
                    # 已经有了槽位信息，那就执行下一步流程
                    self._advance(step, state)
                    continue

            if isinstance(step, ActionFlowStep):
                # 准备action_call，执行action对象，获取到actionResult
                action_call = ActionCall(
                    action_name=step.action,
                    action_kwargs=step.args,
                )
                try:
                    result = await self.action_runner.run(
                        action_call,
                        state,
                    )
                except KeyError:
                    # action 未注册属于流程配置错误，不能让它把整轮对话打成 500。
                    # 这里如实告知用户并结束当前任务，避免卡在无法推进的步骤上。
                    messages.append(BotMessage(
                        text=f"抱歉，暂时还不支持「{step.action}」这个业务操作。"
                    ))
                    state.task_state.active = None
                    return messages
                # 把调用中台系统的结果封装到正在运行的任务的槽位里面
                state.task_state.active.slots.update(result.slot_updates)
                self._advance(step, state)
                continue

            if isinstance(step, EndFlowStep):
                state.task_state.active = None
                return messages

        # 超过单轮最大步数仍在推进，说明流程配置可能存在死循环；
        # 这里必须返回已产生的消息，否则调用方会拿到 None
        return messages

    def _advance(
            self,
            step: FlowStep,
            state: DialogueState,
    ) -> None:
        for link in step.next:
            if isinstance(link, StaticLink):
                state.task_state.active.step_id = link.target
                return
            if (
                    isinstance(link, ConditionalLink)
                    and
                    self.condition_evaluator.evaluate(
                        link.condition,
                    {
                            "slots": state.task_state.active.slots,
                        },
                    )
            ):
                state.task_state.active.step_id = link.target
                return
            if isinstance(link, FallbackLink):
                state.task_state.active.step_id = link.target
                return
    # 判断是否有槽位信息，如果有槽位信息就返回false，否则返回true
    async def _run_collect_step(self, step: CollectSlotStep,
                                state: DialogueState,
                                user_message: UserMessage,
                                bot_messages: list[BotMessage]) -> bool:
        # 从对象和正在运行的任务里面去获取槽位信息
        # slot_value = state.task_state.active.slots.get(step.slot_name)
        # if not slot_value:
        # 从聚焦的对象里面获取槽位信息
        self.try_to_fill_slot_from_focused_object(step, state)

        slot_value = state.task_state.active.slots.get(step.slot_name)

        if not slot_value:
            # 如果没有槽位信息就把提示信息返回给用户
            bot_messages.append(await self.response_renderer.render(step.template, state, user_message))
            return True
        else:
            # 配置文件中没有验证信息
            if not step.validation:
                return False
            else:
                # 配置了验证信息 ，那就执行验证条件
                result = self.condition_evaluator.evaluate(step.validation.condition,
                                                           {'slots': state.task_state.active.slots})
                if result: # 验证通过进入下一个步骤
                    return False
                else:
                    # 验证不通过，移除错误的信息，然后给用户提示错误信息
                    state.task_state.active.slots.pop(step.slot_name)
                    bot_messages.append(
                        await self.response_renderer.render(step.validation.failure_template, state, user_message))
                    return True

    def try_to_fill_slot_from_focused_object(self, step, state):
        # 只在槽位为空时用聚焦对象兜底。
        # 用户本轮明确说了另一个订单号（set_slots 已经写入）时，
        # 不能用卡片上的旧订单号把它覆盖掉。
        if state.task_state.active.slots.get(step.slot_name):
            return

        focused_object = state.shared_state.focused_object
        if not focused_object:
            return

        object_slot = focused_object_slot(focused_object)
        if object_slot is None:
            return

        slot_name, slot_value = object_slot
        if slot_name == step.slot_name:
            state.task_state.active.slots[slot_name] = slot_value
