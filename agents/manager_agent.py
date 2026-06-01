import json
import re

from semantic_kernel.connectors.ai.anthropic import AnthropicChatPromptExecutionSettings
from semantic_kernel.contents import ChatHistory

from agents._kernel import create_kernel
from agents.sql_agent import SQLAgent
from agents.workflow_agent import WorkflowAgent
from config import Config
from evals.tracer import Tracer

_ROUTING_SYSTEM = """You are a routing manager for an AI agent system.

Route to the SQL agent for: specific data queries, metric lookups, record retrieval, counts/aggregations.
Route to the workflow agent for: analysis tasks, planning requests, multi-step investigations, strategy.

Respond ONLY with valid JSON — no markdown, no explanation, no code blocks. Exact format:
{"route": "sql" | "workflow", "reasoning": "<one sentence>", "refined_task": "<task reworded for the sub-agent>"}"""


def _extract_json(text: str) -> str:
    match = re.search(r"```(?:json)?\s*([\s\S]+?)\s*```", text)
    return match.group(1) if match else text.strip()


class ManagerAgent:
    def __init__(self, config: Config):
        self._config = config
        kernel = create_kernel(config)
        self._service = kernel.get_service("default")
        self._routing_settings = AnthropicChatPromptExecutionSettings(
            temperature=0.0,
            max_tokens=256,
        )

    async def run(self, task: str, tracer: Tracer) -> dict:
        with tracer.span("ManagerAgent", "routing", {"task": task}) as out:
            routing = await self._get_routing(task)
            out.update(routing)

        route = routing.get("route", "sql")
        sub_task = routing.get("refined_task", task)

        if route == "workflow":
            result = await WorkflowAgent(self._config).run(sub_task, tracer)
        else:
            result = await SQLAgent(self._config).run(sub_task, tracer)

        return {**result, "routing": routing}

    async def _get_routing(self, task: str) -> dict:
        history = ChatHistory()
        history.add_system_message(_ROUTING_SYSTEM)
        history.add_user_message(task)
        results = await self._service.get_chat_message_contents(
            history, settings=self._routing_settings
        )
        return json.loads(_extract_json(results[0].content))
