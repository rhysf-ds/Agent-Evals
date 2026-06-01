import time
from contextlib import contextmanager
from typing import Iterator

from evals.models import AgentTrace, TraceSpan


class Tracer:
    def __init__(self):
        self._spans: list[TraceSpan] = []

    @contextmanager
    def span(self, agent: str, step: str, input_data: dict) -> Iterator[dict]:
        """Context manager for timing a block. Yields a mutable dict to write output into."""
        start = time.monotonic()
        output: dict = {}
        try:
            yield output
        finally:
            self._record(agent, step, input_data, output, (time.monotonic() - start) * 1000)

    def record(self, agent: str, step: str, input_data: dict, output_data: dict, duration_ms: float) -> None:
        """Explicitly record a span when the timing was measured externally."""
        self._record(agent, step, input_data, output_data, duration_ms)

    def _record(self, agent: str, step: str, input_data: dict, output_data: dict, duration_ms: float) -> None:
        self._spans.append(TraceSpan(
            agent=agent,
            step=step,
            input=dict(input_data),
            output=dict(output_data),
            duration_ms=round(duration_ms, 2),
        ))

    def get_trace(self) -> AgentTrace:
        return AgentTrace(spans=list(self._spans))
