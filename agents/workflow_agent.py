import json

from semantic_kernel.connectors.ai.anthropic import AnthropicChatPromptExecutionSettings
from semantic_kernel.contents import ChatHistory

from agents._kernel import create_kernel
from agents.plugins.workflow_plugin import WorkflowPlugin
from config import Config
from evals.tracer import Tracer

_ANALYSIS_SYSTEM = """You are a data analyst. Given a dataset and a task, identify key trends,
anomalies, and performance gaps. Be specific — reference actual numbers from the data."""

_PLAN_SYSTEM = """You are a strategic planning agent. Given a data analysis, produce a structured
improvement plan with the following sections:
- **Analysis Summary**: key findings from the data
- **Root Causes**: why performance is where it is
- **Recommendations**: specific, actionable steps (minimum 3)
- **Success Metrics**: how to measure improvement

Ground every recommendation in the data — no generic advice."""


class WorkflowAgent:
    def __init__(self, config: Config):
        self._config = config
        self._plugin = WorkflowPlugin()
        kernel = create_kernel(config)
        self._service = kernel.get_service("default")
        self._settings = AnthropicChatPromptExecutionSettings(temperature=0.3, max_tokens=2048)

    async def run(self, task: str, tracer: Tracer) -> dict:
        # Step 1: Fetch data (stub — no LLM needed)
        with tracer.span("WorkflowAgent", "fetch_data", {"task": task}) as out:
            raw = await self._plugin.fetch_dataset("sales_q1_2024")
            data = json.loads(raw)
            out.update({"dataset": data["dataset"], "record_count": len(data["records"])})

        # Step 2: Analyse the data with an LLM call
        with tracer.span("WorkflowAgent", "analyze_data", {"record_count": len(data["records"])}) as out:
            analysis = await self._call_llm(
                system=_ANALYSIS_SYSTEM,
                user=f"Task: {task}\n\nDataset:\n{json.dumps(data, indent=2)}",
            )
            out.update({"analysis_chars": len(analysis)})

        # Step 3: Generate the plan from the analysis
        with tracer.span("WorkflowAgent", "create_plan", {"task": task}) as out:
            plan = await self._call_llm(
                system=_PLAN_SYSTEM,
                user=f"Task: {task}\n\nAnalysis:\n{analysis}",
            )
            out.update({"plan_chars": len(plan)})

        response = f"{analysis}\n\n{plan}"
        return {
            "task": task,
            "data_summary": data["summary"],
            "analysis": analysis,
            "plan": plan,
            "response": response,
        }

    async def _call_llm(self, system: str, user: str) -> str:
        history = ChatHistory()
        history.add_system_message(system)
        history.add_user_message(user)
        results = await self._service.get_chat_message_contents(history, settings=self._settings)
        return results[0].content or ""
