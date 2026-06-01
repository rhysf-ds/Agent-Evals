from semantic_kernel.agents import ChatCompletionAgent
from semantic_kernel.contents import ChatHistory
from semantic_kernel.filters.filter_types import FilterTypes

from agents._filters import make_tool_trace_filter
from agents._kernel import create_kernel
from agents.plugins.sql_plugin import SQLPlugin
from config import Config
from evals.tracer import Tracer

_INSTRUCTIONS = """You are a SQL data retrieval agent.

When given a natural language question:
1. Generate the appropriate SQL query to answer it
2. Call execute_query with that SQL
3. Return the results with a concise summary

Always include the SQL you generated in your response."""


class SQLAgent:
    def __init__(self, config: Config):
        self._config = config

    async def run(self, query: str, tracer: Tracer) -> dict:
        plugin = SQLPlugin()
        kernel = create_kernel(self._config)
        kernel.add_plugin(plugin, plugin_name="sql")
        kernel.add_filter(FilterTypes.FUNCTION_INVOCATION, make_tool_trace_filter(tracer, "SQLAgent"))

        agent = ChatCompletionAgent(
            kernel=kernel,
            name="SQLAgent",
            instructions=_INSTRUCTIONS,
        )

        history = ChatHistory()
        history.add_user_message(query)

        response_content = ""
        async for msg in agent.invoke(history):
            response_content = msg.content or response_content

        return {
            "query": query,
            "sql": plugin.last_sql,
            "response": response_content,
        }
