import time
import uuid
from dataclasses import asdict

from gange.domain.messages import ProcessResult, UserMessage, MessageType, BotMessage
from gange.domain.state import DialogueState, Turn, FocusedObject
from gange.knowledge.handler import KnowledgeHandler
from gange.plan.models import TurnPlan, TurnPlanValidationResult, ClarifyReason
from gange.plan.turn_plan_validation import TurnPlanValidation
from gange.plan.turn_planer import TurnPlaner
from gange.respond.chitchat import ChitchatResponder
from gange.respond.clarify import ClarifyResponder
from gange.task.command.models import SetSlotsCommand
from gange.task.flow.focused_object_slots import focused_object_slot
from gange.task.flow.models import Flow
from gange.task.flow.steps import FlowStep, CollectSlotStep
from gange.task.handler import TaskHandler


class DialogueEngine:

    def __init__(self, turn_planer:TurnPlaner,
                 turn_plan_validation:TurnPlanValidation,
                 task_handler:TaskHandler,
                 knowledge_handler:KnowledgeHandler,
                 chitchat_responder:ChitchatResponder,
                 clarify_responder:ClarifyResponder):
        self._turn_planer = turn_planer
        self._turn_plan_validation = turn_plan_validation
        self._task_handler = task_handler
        self._knowledge_handler=knowledge_handler
        self._chitchat_responder=chitchat_responder
        self._clarify_responder=clarify_responder


    async def process_message(self, state:DialogueState,
                              user_message:UserMessage)->ProcessResult:
        # 1 准备当前会话
        self._prepare_session(state)

        # 2 准备本轮Turn
        turn = Turn(turn_id=str(uuid.uuid4()),user_message=user_message)

        # 3 判断消息类型
        # 文本类型消息
        if user_message.type == MessageType.TEXT:
            messages:list[BotMessage] = await self._execute_text_message(user_message,state)
        else: # 对象类型消息
            messages:list[BotMessage] = await self._execute_object_message(user_message,state)

        # 4 提交本轮对话记录
        ## 封装list[BotMessage]到turn对象
        turn.bot_messages.extend(messages)
        # 放到当前session里面
        state.shared_state.sessions[-1].turns.append(turn)

        # 5 返回本轮回复
        return ProcessResult(
            sender_id=user_message.sender_id,
            message_id=user_message.message_id,
            messages=messages
        )

    # 1 准备当前session会话
    def _prepare_session(self, state:DialogueState):
        # 判断当前session存在
        # 不存在session
        if not state.shared_state.sessions:
            # 创建session
            state.shared_state.create_session()

        else: # 存在session
            # 判断session是否过期,
            current_session = state.shared_state.sessions[-1]
            # 获取当前时间戳
            now = time.time()
            # 60分钟不活跃过期
            if now - current_session.last_activity_at > 60*60 :
                # 手动session过期
                state.shared_state.close_current_session()
                # 创建新session
                state.shared_state.create_session()
            else:  # session没有过期
                # 更新最后活跃时间当前时间
                current_session.last_activity_at = now

    # 2 处理文本类型消息
    async def _execute_text_message(self,
                              user_message:UserMessage,
                              state:DialogueState) -> list[BotMessage]:
        # 1 根据user_message文本提问信息，调用llm，进行意图识别
        # 识别执行哪个轨道：任务流程、知识检索、闲聊；
        # 如果任务流程，识别流程id
        turnPlan: TurnPlan = await self._turn_planer.plan(user_message=user_message,
                                                        state=state,
                                                        flow_catalog=self._task_handler.flows)

        # 2 对llm意图识别结果校验
        ## 比如识别有两个轨道，任务流程识别流程id不存在......
        validation: TurnPlanValidationResult = self._turn_plan_validation.validate(
            turn_plan=turnPlan,
            state=state,
            flow_catalog=self._task_handler.flows)

        # 3 校验失败，调用反问澄清组件
        if not validation.valid:
            return [await self._clarify_responder.respond(
                user_message=user_message,
                state=state,
                reason=validation.reason,
            )]

        # 4 校验成功，根据识别不同轨道，调用不同handler处理，
        # 识别任务流程，调用TaskHandler方法执行
        if turnPlan.task:
            return await self._task_handler.handle(
                commands=turnPlan.task.commands,
                state=state,
                user_message=user_message,
            )

        # 知识检索
        if turnPlan.knowledge:
            return await self._knowledge_handler.handle(
                intents=turnPlan.knowledge.intents,
                state=state,
                user_message=user_message,
            )

        # 闲聊
        if turnPlan.chitchat:
            return [await self._chitchat_responder.respond(
                state=state,
                user_message=user_message,
            )]

        # 兜底：正常不会走到这里，保证方法永远返回 list[BotMessage]
        return [await self._clarify_responder.respond(
            user_message=user_message,
            state=state,
            reason=ClarifyReason.MISSING_TRACK,
        )]

    # 处理对象类型消息
    async def _execute_object_message(self, user_message: UserMessage, state: DialogueState) -> list[BotMessage]:

        state.shared_state.focused_object = FocusedObject(**asdict(user_message.object))
        # 判断对象是否可以用当前任务的槽位信息里面
        if self._can_fill_slot(state):
            # taskhandler
            object_slot = focused_object_slot(user_message.object)
            if object_slot is None:
                slots = {}
            else:
                slot_name, slot_value = object_slot
                slots = {slot_name: slot_value}
            command = SetSlotsCommand(command='set_slots', slots=slots)
            return await self._task_handler.handle([command], state, user_message)

        # 对象无法填充到任何槽位，询问用户想用这个对象做什么
        return [await self._clarify_responder.respond(
            user_message=user_message,
            state=state,
            reason=ClarifyReason.OBJECT_REQUIRES_INTENT,
        )]

    # 判断对象是否可以填充到当前任务的槽位里面
    def _can_fill_slot(self, state: DialogueState) -> bool:
        active_task = state.task_state.active
        if not active_task:
            return False

        flow: Flow = self._task_handler.flows.flows.get(active_task.flow_id)
        if flow is None:
            return False

        try:
            step: FlowStep = flow.get_step_by_id(active_task.step_id)
        except ValueError:
            # step_id 为空或指向不存在的步骤
            return False

        if not isinstance(step, CollectSlotStep):
            return False

        object_slot = focused_object_slot(state.shared_state.focused_object)
        if object_slot is None:
            return False

        slot_name, _ = object_slot
        return slot_name == step.slot_name
