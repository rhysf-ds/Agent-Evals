import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    anthropic_api_key: str
    claude_model: str
    judge_pass_threshold: float
    default_latency_threshold_ms: int


def load_config() -> Config:
    return Config(
        anthropic_api_key=os.environ["ANTHROPIC_API_KEY"],
        claude_model=os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-6"),
        judge_pass_threshold=float(os.environ.get("JUDGE_PASS_THRESHOLD", "3.5")),
        default_latency_threshold_ms=int(os.environ.get("DEFAULT_LATENCY_THRESHOLD_MS", "10000")),
    )
