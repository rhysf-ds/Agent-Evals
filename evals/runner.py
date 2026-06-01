from pathlib import Path

import yaml

from agents.manager_agent import ManagerAgent
from agents.sql_agent import SQLAgent
from agents.workflow_agent import WorkflowAgent
from config import Config
from evals.assertions.rules import (
    check_latency,
    check_plan_sections,
    check_routing,
    check_sql_clauses,
    check_step_count,
    check_step_sequence,
    check_tool_called,
    check_tool_not_called,
)
from evals.judges.llm_judge import LLMJudge
from evals.models import AssertionResult, EvalReport, EvalResult
from evals.tracer import Tracer


class EvalRunner:
    def __init__(self, config: Config):
        self._config = config
        self._judge = LLMJudge(config)

    async def run_suite(self, suite_path: str) -> EvalReport:
        suite_name = Path(suite_path).stem.replace("_cases", "")
        cases = self._load_cases(suite_path)

        results = []
        for case in cases:
            result = await self._run_case(case, suite_name)
            results.append(result)

        return EvalReport(suite=suite_name, results=results)

    def _load_cases(self, path: str) -> list[dict]:
        with open(path) as f:
            data = yaml.safe_load(f)
        return data["cases"]

    async def _run_case(self, case: dict, suite_name: str) -> EvalResult:
        tracer = Tracer()
        output: dict = {}
        error: str | None = None

        try:
            output = await self._invoke_agent(case, tracer)
        except Exception as e:
            error = f"{type(e).__name__}: {e}"

        trace = tracer.get_trace()
        assertion_results = self._run_assertions(case, output, trace)

        judge_scores = []
        if "judge" in case and not error:
            judge_scores = await self._judge.evaluate(
                input_text=case["input"],
                output_text=output.get("response", str(output)),
                trace=trace,
                criteria=case["judge"]["criteria"],
                pass_threshold=self._config.judge_pass_threshold,
            )

        return EvalResult(
            case_id=case["id"],
            description=case.get("description", ""),
            suite=suite_name,
            assertion_results=assertion_results,
            judge_scores=judge_scores,
            trace=trace,
            error=error,
        )

    async def _invoke_agent(self, case: dict, tracer: Tracer) -> dict:
        agent_type = case.get("agent", "manager")
        task = case["input"]

        if agent_type == "sql":
            return await SQLAgent(self._config).run(task, tracer)
        elif agent_type == "workflow":
            return await WorkflowAgent(self._config).run(task, tracer)
        else:
            return await ManagerAgent(self._config).run(task, tracer)

    def _run_assertions(self, case: dict, output: dict, trace) -> list[AssertionResult]:
        assertions = case.get("assertions", {})
        results = []

        if "routing" in assertions:
            results.append(check_routing(trace, assertions["routing"]))

        if "sql_clauses" in assertions:
            results.append(check_sql_clauses(output, assertions["sql_clauses"]))

        if "plan_sections" in assertions:
            results.append(check_plan_sections(output, assertions["plan_sections"]))

        if "latency_threshold_ms" in assertions:
            results.append(check_latency(trace, assertions["latency_threshold_ms"]))

        if "max_steps" in assertions:
            results.append(check_step_count(trace, assertions["max_steps"]))

        for item in assertions.get("tools_called", []):
            results.append(check_tool_called(trace, item["agent"], item["step"]))

        for item in assertions.get("tools_not_called", []):
            results.append(check_tool_not_called(trace, item["agent"], item["step"]))

        seq = assertions.get("step_sequence")
        if seq:
            results.append(check_step_sequence(trace, seq["agent"], seq["steps"]))

        return results
