from dataclasses import dataclass, field
from typing import Any


@dataclass
class TraceSpan:
    agent: str
    step: str
    input: dict[str, Any]
    output: dict[str, Any]
    duration_ms: float


@dataclass
class AgentTrace:
    spans: list[TraceSpan] = field(default_factory=list)

    @property
    def total_duration_ms(self) -> float:
        return sum(s.duration_ms for s in self.spans)

    def get_agent_spans(self, agent: str) -> list[TraceSpan]:
        return [s for s in self.spans if s.agent == agent]


@dataclass
class AssertionResult:
    name: str
    passed: bool
    message: str
    actual: Any = None
    expected: Any = None


@dataclass
class JudgeScore:
    criterion: str
    score: float
    reasoning: str
    passed: bool


@dataclass
class EvalResult:
    case_id: str
    description: str
    suite: str
    assertion_results: list[AssertionResult]
    judge_scores: list[JudgeScore]
    trace: AgentTrace
    error: str | None = None

    @property
    def assertions_passed(self) -> bool:
        return all(a.passed for a in self.assertion_results)

    @property
    def judge_passed(self) -> bool:
        return all(j.passed for j in self.judge_scores)

    @property
    def passed(self) -> bool:
        return self.assertions_passed and self.judge_passed and self.error is None


@dataclass
class EvalReport:
    suite: str
    results: list[EvalResult]

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def num_passed(self) -> int:
        return sum(1 for r in self.results if r.passed)

    @property
    def num_failed(self) -> int:
        return self.total - self.num_passed

    @property
    def pass_rate(self) -> float:
        return self.num_passed / self.total if self.total else 0.0

    def avg_judge_score(self, criterion: str) -> float:
        scores = [j.score for r in self.results for j in r.judge_scores if j.criterion == criterion]
        return sum(scores) / len(scores) if scores else 0.0

    def avg_latency_ms(self) -> float:
        return sum(r.trace.total_duration_ms for r in self.results) / self.total if self.total else 0.0

    def all_criteria(self) -> set[str]:
        return {j.criterion for r in self.results for j in r.judge_scores}
