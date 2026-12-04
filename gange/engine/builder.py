from pathlib import Path

from gange.clients.llm_client import llm
from gange.engine.dialogue_engine import DialogueEngine
from gange.knowledge.handler import KnowledgeHandler
from gange.knowledge.intents import KNOWLEDGE_INTENTS
from gange.knowledge.providers import APIOrderProvider, APIProductProvider, RAGProvider, FAQProvider
from gange.knowledge.registry import KnowledgeProviderRegistry
from gange.knowledge.responder import KnowledgeResponder
from gange.plan.turn_plan_validation import TurnPlanValidation
from gange.respond.chitchat import ChitchatResponder
from gange.respond.clarify import ClarifyResponder
from gange.task.action.builder import register_service_action
from gange.task.action.registry import ActionRegistry
from gange.task.action.runner import ActionRunner
from gange.task.command.processor import CommandProcessor
from gange.task.flow.executor import FlowExecutor
from gange.task.flow.loader import FlowLoader
from gange.task.flow.models import FlowCatalog
from gange.task.handler import TaskHandler
from gange.task.lifecycle.responder import TaskLifecycleResponder
from gange.task.response.renderer import ResponseRenderer
from gange.plan.turn_planer import TurnPlaner
from gange.task.flow.conditions import ConditionEvaluator


def build_dailogue_engine() -> DialogueEngine:
    # 获取yaml文件所有数据，FlowCatalog
    flow_path = Path(__file__).parents[2] / "flow_config" / "user_flows.yml"
    flow_catalog: FlowCatalog = FlowLoader().load(flow_path)

    turn_planner = TurnPlaner()
    turn_plan_validator = TurnPlanValidation(knowledge_intents=KNOWLEDGE_INTENTS)

    command_processor = CommandProcessor()
    task_lifecycle = TaskLifecycleResponder(flows=flow_catalog)

    response_renderer = ResponseRenderer(llm=llm)
    registry = ActionRegistry()
    # 业务对应action，注册字典里面
    register_service_action(registry)
    action_runner = ActionRunner(registry=registry)

    flow_executor = FlowExecutor(
        response_renderer=response_renderer,
        action_runner=action_runner,
        condition_evaluator=ConditionEvaluator()
    )

    task_handler = TaskHandler(
        command_processor=command_processor,
        lifecycle_responder=task_lifecycle,
        flow_executor=flow_executor,
        flows=flow_catalog)

    provider_registry = KnowledgeProviderRegistry([
        APIOrderProvider(),
        APIProductProvider(),
        RAGProvider(),
        FAQProvider()
    ])
    knowledge_responder = KnowledgeResponder()
    knowledge_handler = KnowledgeHandler(
        knowledge_intents=KNOWLEDGE_INTENTS,
        provider_registry=provider_registry,
        knowledge_responder=knowledge_responder
    )
    chitchat_responder = ChitchatResponder(llm=llm)
    clarify_responder = ClarifyResponder(llm=llm)
    return DialogueEngine(
        turn_planer=turn_planner,
        turn_plan_validation=turn_plan_validator,
        task_handler=task_handler,
        knowledge_handler=knowledge_handler,
        chitchat_responder=chitchat_responder,
        clarify_responder=clarify_responder
    )
