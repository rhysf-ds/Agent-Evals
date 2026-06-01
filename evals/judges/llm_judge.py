import json
import re

from semantic_kernel.connectors.ai.anthropic import AnthropicChatCompletion, AnthropicChatPromptExecutionSettings
from semantic_kernel.contents import ChatHistory

from config import Config
from evals.models import AgentTrace, JudgeScore

_SYSTEM_PROMPT = """\
You are an expert evaluator for AI agent outputs. Score the agent's response against each criterion.

Scoring scale:
1 = Poor      — does not meet the criterion
2 = Weak      — partially meets it with significant gaps
3 = Adequate  — meets it but with clear room for improvement
4 = Good      — meets it well, minor gaps only
5 = Excellent — fully meets it, nothing significant missing

Be objective. Use the full scale — avoid clustering at 3 or 4."""

_USER_TEMPLATE = """\
Task given to agent:
{input}

Agent output:
{output}

Evaluation criteria:
{criteria}

Return ONLY valid JSON — no markdown, no explanation, no code blocks. Exact format:
{{
  "scores": {{
    "<criterion_name>": {{"score": <integer 1-5>, "reasoning": "<one concise sentence>"}}
  }}
}}"""


def _extract_json(text: str) -> str:
    match = re.search(r"```(?:json)?\s*([\s\S]+?)\s*```", text)
    return match.group(1) if match else text.strip()


class LLMJudge:
    def __init__(self, config: Config):
        self._service = AnthropicChatCompletion(
            service_id="judge",
            ai_model_id=config.claude_model,
            api_key=config.anthropic_api_key,
        )
        self._settings = AnthropicChatPromptExecutionSettings(
            temperature=0.0,
            max_tokens=1024,
        )

    async def evaluate(
        self,
        input_text: str,
        output_text: str,
        trace: AgentTrace,
        criteria: dict[str, str],
        pass_threshold: float = 3.5,
    ) -> list[JudgeScore]:
        criteria_lines = "\n".join(f"- {name}: {desc}" for name, desc in criteria.items())

        history = ChatHistory()
        history.add_system_message(_SYSTEM_PROMPT)
        history.add_user_message(_USER_TEMPLATE.format(
            input=input_text,
            output=output_text[:3000],
            criteria=criteria_lines,
        ))

        results = await self._service.get_chat_message_contents(history, settings=self._settings)
        parsed = json.loads(_extract_json(results[0].content))

        scores = []
        for criterion, data in parsed["scores"].items():
            score = float(data["score"])
            scores.append(JudgeScore(
                criterion=criterion,
                score=score,
                reasoning=data["reasoning"],
                passed=score >= pass_threshold,
            ))
        return scores
