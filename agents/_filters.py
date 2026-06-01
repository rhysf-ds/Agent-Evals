import time
from typing import Any, Awaitable, Callable

from evals.tracer import Tracer


def make_tool_trace_filter(tracer: Tracer, agent_name: str) -> Callable:
    """
    Returns an SK FUNCTION_INVOCATION filter that records a trace span for every
    plugin tool call made by the agent. SK internals (no plugin_name) are skipped.
    """
    async def filter(context: Any, next: Callable[..., Awaitable[None]]) -> None:
        if not getattr(context.function, "plugin_name", None):
            await next(context)
            return

        start = time.monotonic()
        await next(context)
        duration_ms = (time.monotonic() - start) * 1000

        args: dict = {}
        if context.arguments:
            try:
                args = {k: str(context.arguments[k]) for k in context.arguments}
            except Exception:
                pass

        result_str = ""
        if context.result is not None:
            try:
                result_str = str(context.result)[:500]
            except Exception:
                pass

        tracer.record(
            agent=agent_name,
            step=context.function.name,
            input_data=args,
            output_data={"result": result_str},
            duration_ms=round(duration_ms, 2),
        )

    return filter
