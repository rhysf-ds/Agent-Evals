from evals.models import AgentTrace, AssertionResult


def check_routing(trace: AgentTrace, expected_agent: str) -> AssertionResult:
    routing_spans = [s for s in trace.spans if s.agent == "ManagerAgent" and s.step == "routing"]
    if not routing_spans:
        return AssertionResult(
            name="routing",
            passed=False,
            message="No routing span found in trace — ManagerAgent may not have been invoked",
        )
    actual = routing_spans[0].output.get("route", "")
    passed = actual == expected_agent
    return AssertionResult(
        name="routing",
        passed=passed,
        message=f"Routed to '{actual}'" if passed else f"Expected '{expected_agent}', got '{actual}'",
        actual=actual,
        expected=expected_agent,
    )


def check_sql_clauses(output: dict, required_clauses: list[str]) -> AssertionResult:
    sql = output.get("sql", "").upper()
    missing = [c.upper() for c in required_clauses if c.upper() not in sql]
    passed = len(missing) == 0
    return AssertionResult(
        name="sql_clauses",
        passed=passed,
        message="All required SQL clauses present" if passed else f"Missing clauses: {missing}",
        actual=sql[:300] if sql else "(no sql captured)",
        expected=required_clauses,
    )


def check_plan_sections(output: dict, required_sections: list[str]) -> AssertionResult:
    text = (output.get("plan", "") + " " + output.get("response", "")).lower()
    missing = [s for s in required_sections if s.lower() not in text]
    passed = len(missing) == 0
    return AssertionResult(
        name="plan_sections",
        passed=passed,
        message="All required sections present" if passed else f"Missing sections: {missing}",
        actual=None,
        expected=required_sections,
    )


def check_latency(trace: AgentTrace, threshold_ms: int, agent: str | None = None) -> AssertionResult:
    if agent:
        spans = trace.get_agent_spans(agent)
        duration = sum(s.duration_ms for s in spans)
        label = f"{agent} latency"
    else:
        duration = trace.total_duration_ms
        label = "total latency"

    passed = duration <= threshold_ms
    symbol = "<=" if passed else ">"
    return AssertionResult(
        name="latency",
        passed=passed,
        message=f"{label}: {duration:.0f}ms {symbol} {threshold_ms}ms",
        actual=round(duration, 2),
        expected=threshold_ms,
    )


def check_step_count(trace: AgentTrace, max_steps: int) -> AssertionResult:
    actual = len(trace.spans)
    passed = actual <= max_steps
    return AssertionResult(
        name="step_count",
        passed=passed,
        message=f"{actual} spans {'<=' if passed else '>'} {max_steps} max",
        actual=actual,
        expected=max_steps,
    )


def check_tool_called(trace: AgentTrace, agent: str, step: str) -> AssertionResult:
    """Assert that a specific agent+step span appears at least once in the trace."""
    matches = [s for s in trace.spans if s.agent == agent and s.step == step]
    passed = len(matches) > 0
    return AssertionResult(
        name="tool_called",
        passed=passed,
        message=f"'{agent}.{step}' called {len(matches)}x" if passed else f"'{agent}.{step}' was never called",
        actual=[f"{s.agent}.{s.step}" for s in trace.spans],
        expected=f"{agent}.{step}",
    )


def check_tool_not_called(trace: AgentTrace, agent: str, step: str) -> AssertionResult:
    """Assert that a specific agent+step span does NOT appear in the trace."""
    matches = [s for s in trace.spans if s.agent == agent and s.step == step]
    passed = len(matches) == 0
    return AssertionResult(
        name="tool_not_called",
        passed=passed,
        message=f"'{agent}.{step}' correctly not called" if passed else f"'{agent}.{step}' called unexpectedly ({len(matches)}x)",
        actual=[f"{s.agent}.{s.step}" for s in trace.spans],
        expected=f"not {agent}.{step}",
    )


def check_step_sequence(trace: AgentTrace, agent: str, expected_steps: list[str]) -> AssertionResult:
    """
    Assert that an agent's steps appear in the expected order.
    Checks for an ordered subsequence — other steps in between are allowed.
    """
    actual_steps = [s.step for s in trace.spans if s.agent == agent]

    pos = 0
    for expected in expected_steps:
        while pos < len(actual_steps) and actual_steps[pos] != expected:
            pos += 1
        if pos >= len(actual_steps):
            return AssertionResult(
                name="step_sequence",
                passed=False,
                message=f"Step '{expected}' missing or out of order. Actual {agent} steps: {actual_steps}",
                actual=actual_steps,
                expected=expected_steps,
            )
        pos += 1

    return AssertionResult(
        name="step_sequence",
        passed=True,
        message=f"{agent} steps in correct order: {expected_steps}",
        actual=actual_steps,
        expected=expected_steps,
    )
